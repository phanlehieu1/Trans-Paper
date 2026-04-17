import os
import re
from pathlib import Path
from dataclasses import dataclass

COMMAND_RE = re.compile(r'\\(input|include|bibliography)\s*\{([^}]+)\}')

@dataclass
class SourceLocation:
    file_path: str
    line_number: int

def split_comment(line: str) -> tuple[str, str]:
    '''Splits a line into (code_part, comment_part).'''
    in_backslash = False
    for i, char in enumerate(line):
        if char == '\\':
            in_backslash = not in_backslash
        elif char == '%':
            if not in_backslash:
                return line[:i], line[i:]
            in_backslash = False
        else:
            in_backslash = False
    return line, ""

def resolve_file(current_dir: Path, target: str) -> Path | None:
    target_path = current_dir / target
    if target_path.is_file():
        return target_path.resolve()
    
    if not target.endswith('.tex'):
        target_path_tex = current_dir / (target + '.tex')
        if target_path_tex.is_file():
            return target_path_tex.resolve()
            
    return None

def flatten(file_path: str | Path) -> tuple[str, list[SourceLocation]]:
    '''
    Flattens a LaTeX file by recursively replacing \input and \include commands
    with the contents of the referenced files.
    
    Returns:
        A tuple of (flattened_text, source_map) where source_map is a list of
        SourceLocation objects corresponding to each line in the flattened_text.
    '''
    visited = set()
    flattened_lines = []
    source_map = []
    
    def process_file(current_file_path: Path):
        resolved_path = current_file_path.resolve()
        if resolved_path in visited:
            return
            
        visited.add(resolved_path)
        current_dir = resolved_path.parent
        
        try:
            with open(resolved_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
        except Exception:
            visited.remove(resolved_path)
            return

        for line_num, line in enumerate(lines, 1):
            line_str = line.rstrip('\n')
            code_part, comment_part = split_comment(line_str)
            
            matches = list(COMMAND_RE.finditer(code_part))
            if not matches:
                flattened_lines.append(line_str)
                source_map.append(SourceLocation(str(resolved_path), line_num))
                continue
                
            last_idx = 0
            for match in matches:
                start, end = match.span()
                cmd = match.group(1)
                target_file = match.group(2)
                
                before_text = code_part[last_idx:start]
                if before_text:
                    flattened_lines.append(before_text)
                    source_map.append(SourceLocation(str(resolved_path), line_num))
                
                target_path = resolve_file(current_dir, target_file)
                
                if target_path:
                    if cmd == 'include':
                        flattened_lines.append(r'\clearpage')
                        source_map.append(SourceLocation(str(resolved_path), line_num))

                    process_file(target_path)

                    if cmd == 'include':
                        flattened_lines.append(r'\clearpage')
                        source_map.append(SourceLocation(str(resolved_path), line_num))
                elif cmd == 'bibliography':
                    # If \bibliography is called, look for a corresponding .bbl file in the same directory as the main file
                    # We usually assume the .bbl has the same name as the main tex file, or we can look for it
                    # But the simplest is to look for `main.bbl` in the directory, or a `.bbl` matching the current file
                    bbl_path = start_path.with_suffix('.bbl')
                    if bbl_path.is_file():
                        try:
                            with open(bbl_path, 'r', encoding='utf-8') as f:
                                bbl_content = f.read()
                            flattened_lines.append(bbl_content)
                            # Append source map roughly for the bbl lines
                            for _ in bbl_content.splitlines():
                                source_map.append(SourceLocation(str(bbl_path), line_num))
                        except Exception:
                            failed_cmd = code_part[start:end]
                            flattened_lines.append(failed_cmd)
                            source_map.append(SourceLocation(str(resolved_path), line_num))
                    else:
                        # Fallback to keep the original command if .bbl is not found
                        failed_cmd = code_part[start:end]
                        flattened_lines.append(failed_cmd)
                        source_map.append(SourceLocation(str(resolved_path), line_num))
                else:
                    failed_cmd = code_part[start:end]
                    flattened_lines.append(failed_cmd)
                    source_map.append(SourceLocation(str(resolved_path), line_num))
                    
                last_idx = end
            
            after_text = code_part[last_idx:] + comment_part
            if after_text:
                flattened_lines.append(after_text)
                source_map.append(SourceLocation(str(resolved_path), line_num))
                
        visited.remove(resolved_path)
        
    start_path = Path(file_path)
    if not start_path.is_file():
        start_path_tex = start_path.with_suffix('.tex')
        if start_path_tex.is_file():
            start_path = start_path_tex
            
    process_file(start_path)
    
    return "\n".join(flattened_lines), source_map
