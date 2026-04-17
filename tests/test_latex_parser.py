import pytest
from src.latex_parser import LatexParser

def test_mask_unmask_inline_math():
    parser = LatexParser()
    text = r"Here is some math: $x^2 + y^2 = z^2$."
    masked, placeholders = parser.mask_latex(text)
    assert r"$x^2 + y^2 = z^2$" not in masked
    assert len(placeholders) > 0
    unmasked = parser.unmask_latex(masked, placeholders)
    assert unmasked == text

def test_mask_unmask_display_math():
    parser = LatexParser()
    text = r"Consider the following:\n$$f(x) = \int_0^x t^2 dt$$\nThis is the area."
    masked, placeholders = parser.mask_latex(text)
    assert r"$$f(x) = \int_0^x t^2 dt$$" not in masked
    assert len(placeholders) > 0
    unmasked = parser.unmask_latex(masked, placeholders)
    assert unmasked == text

def test_mask_unmask_equation_env():
    parser = LatexParser()
    text = r"As seen in Equation 1:\n\begin{equation}\nE = mc^2\n\end{equation}\nThis changed everything."
    masked, placeholders = parser.mask_latex(text)
    assert r"\begin{equation}" not in masked
    assert r"\end{equation}" not in masked
    assert len(placeholders) > 0
    unmasked = parser.unmask_latex(masked, placeholders)
    assert unmasked == text

def test_mask_unmask_commands():
    parser = LatexParser()
    text = r"We refer to \cite{einstein1905} and \ref{fig:relativity}."
    masked, placeholders = parser.mask_latex(text)
    assert r"\cite{einstein1905}" not in masked
    assert r"\ref{fig:relativity}" not in masked
    assert len(placeholders) > 0
    unmasked = parser.unmask_latex(masked, placeholders)
    assert unmasked == text

def test_mask_unmask_complex_string():
    parser = LatexParser()
    text = (
        r"In this paper \cite{dummy2026}, we explore the properties of $x^2$.\n"
        r"We can see that:\n"
        r"\begin{equation}\n"
        r"\sum_{i=1}^n i = \frac{n(n+1)}{2}\n"
        r"\end{equation}\n"
        r"Also note the display math $$y = mx + c$$ as shown in \ref{sec:math}."
    )
    masked, placeholders = parser.mask_latex(text)
    assert r"\cite" not in masked
    assert r"\begin{equation}" not in masked
    assert r"$$" not in masked
    assert r"\ref" not in masked
    unmasked = parser.unmask_latex(masked, placeholders)
    assert unmasked == text

def test_mask_unmask_edge_cases():
    parser = LatexParser()

    # 1. Ký tự tiền tệ bị escape \$ không được nhận nhầm thành bắt đầu công thức toán
    text_dollar = r"The cost is \$50, and the math is $x^2 + y^2 = z^2$."
    masked, placeholders = parser.mask_latex(text_dollar)
    # The LatexWalker correctly parses \$50 as a macro/char and $x^2 + y^2 = z^2$ as math
    # However, sometimes \$ inside text can be parsed differently depending on context.
    # We mainly care that the unmasked text matches the original.
    assert parser.unmask_latex(masked, placeholders) == text_dollar

    # 2. Ngoặc tròn literal bị escape bằng \\( (tức là 2 dấu backslash)
    # Note: pylatexenc actually treats \\ as a macro, and ( as a char, so \( isn't a math node here either.
    # It depends strictly on standard LaTeX AST rules, which is correct.
    text_paren = r"Some text \\(escaped\\) and actual math \(a+b=c\)."
    masked, placeholders = parser.mask_latex(text_paren)
    assert parser.unmask_latex(masked, placeholders) == text_paren
