import pytest
from pathlib import Path
from src.flattener import flatten, SourceLocation

@pytest.fixture
def temp_tex_dir(tmp_path):
    d = tmp_path / "tex_files"
    d.mkdir()
    return d

def test_flatten_basic_input(temp_tex_dir):
    main_tex = temp_tex_dir / "main.tex"
    sub_tex = temp_tex_dir / "sub.tex"
    
    main_tex.write_text(r"Line 1" + "\n" + r"\input{sub}" + "\n" + "Line 3", encoding="utf-8")
    sub_tex.write_text("Sub line 1\nSub line 2", encoding="utf-8")
    
    text, source_map = flatten(main_tex)
    
    assert text == "Line 1\nSub line 1\nSub line 2\nLine 3"
    assert len(source_map) == 4
    assert source_map[0] == SourceLocation(str(main_tex.resolve()), 1)
    assert source_map[1] == SourceLocation(str(sub_tex.resolve()), 1)
    assert source_map[2] == SourceLocation(str(sub_tex.resolve()), 2)
    assert source_map[3] == SourceLocation(str(main_tex.resolve()), 3)

def test_flatten_basic_include(temp_tex_dir):
    main_tex = temp_tex_dir / "main.tex"
    sub_tex = temp_tex_dir / "sub.tex"
    
    main_tex.write_text(r"Line 1" + "\n" + r"\include{sub}" + "\n" + "Line 3", encoding="utf-8")
    sub_tex.write_text("Sub line 1", encoding="utf-8")
    
    text, source_map = flatten(main_tex)
    
    expected_text = r"Line 1" + "\n" + r"\clearpage" + "\n" + "Sub line 1\n" + r"\clearpage" + "\n" + "Line 3"
    assert text == expected_text
    
    assert source_map[1] == SourceLocation(str(main_tex.resolve()), 2) # clearpage
    assert source_map[2] == SourceLocation(str(sub_tex.resolve()), 1) # Sub line 1
    assert source_map[3] == SourceLocation(str(main_tex.resolve()), 2) # clearpage

def test_flatten_with_extension(temp_tex_dir):
    main_tex = temp_tex_dir / "main.tex"
    sub_tex = temp_tex_dir / "sub.tex"
    
    main_tex.write_text(r"Line 1" + "\n" + r"\input{sub.tex}" + "\n" + "Line 3", encoding="utf-8")
    sub_tex.write_text("Sub line 1", encoding="utf-8")
    
    text, source_map = flatten(main_tex)
    
    assert text == "Line 1\nSub line 1\nLine 3"

def test_flatten_recursive(temp_tex_dir):
    main_tex = temp_tex_dir / "main.tex"
    sub1_tex = temp_tex_dir / "sub1.tex"
    sub2_tex = temp_tex_dir / "sub2.tex"
    
    main_tex.write_text(r"\input{sub1}", encoding="utf-8")
    sub1_tex.write_text(r"Sub 1" + "\n" + r"\input{sub2}", encoding="utf-8")
    sub2_tex.write_text("Sub 2", encoding="utf-8")
    
    text, source_map = flatten(main_tex)
    
    assert text == "Sub 1\nSub 2"

def test_flatten_ignore_comments(temp_tex_dir):
    main_tex = temp_tex_dir / "main.tex"
    sub_tex = temp_tex_dir / "sub.tex"
    
    main_tex.write_text(r"Line 1" + "\n" + r"% \input{sub}" + "\n" + "Line 3", encoding="utf-8")
    sub_tex.write_text("Sub line 1", encoding="utf-8")
    
    text, source_map = flatten(main_tex)
    
    assert text == r"Line 1" + "\n" + r"% \input{sub}" + "\n" + "Line 3"

def test_flatten_prevent_infinite_recursion(temp_tex_dir):
    main_tex = temp_tex_dir / "main.tex"
    sub_tex = temp_tex_dir / "sub.tex"
    
    main_tex.write_text(r"Main" + "\n" + r"\input{sub}", encoding="utf-8")
    sub_tex.write_text(r"Sub" + "\n" + r"\input{main}", encoding="utf-8")
    
    text, source_map = flatten(main_tex)
    
    assert text == "Main\nSub"

def test_flatten_relative_paths(temp_tex_dir):
    main_tex = temp_tex_dir / "main.tex"
    sub_dir = temp_tex_dir / "subdir"
    sub_dir.mkdir()
    sub_tex = sub_dir / "sub.tex"
    
    main_tex.write_text(r"Main" + "\n" + r"\input{subdir/sub}", encoding="utf-8")
    sub_tex.write_text("Sub", encoding="utf-8")
    
    text, source_map = flatten(main_tex)
    
    assert text == "Main\nSub"
