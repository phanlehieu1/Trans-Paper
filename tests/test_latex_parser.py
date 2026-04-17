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

def test_realworld_paragraph():
    parser = LatexParser()
    text = r"""Although our compute estimates scale linearly with Transformer depth, measured wall-clock speedups (Table~\ref{tab:scaling_steps}) can deviate because not all inference cost is depth-dependent. In our MDLM implementation, the input/output embedding and, in particular, the final vocabulary projection dominate runtime for smaller models, and these layers are identical across the heavy and light variants. Profiling confirms this effect: for the 4-block model, the output layer accounts for the majority of runtime ($\approx 81.6\%$), whereas the Transformer blocks contribute only $\approx 18.2\%$; for the 12-block model, the output layer remains substantial ($\approx 59.9\%$) while blocks account for $\approx 40.0\%$. As a result, reducing depth primarily affects the block compute and yields smaller end-to-end speedups than predicted by FLOPs alone. This mismatch is expected to diminish at larger scales and/or in regimes where block compute dominates (e.g., larger hidden sizes, longer sequences, or architectures where the output projection is relatively less significant). Therefore, FLOPs savings should be interpreted as an upper bound on realized wall-clock gains unless the non-depth-dependent components (e.g., vocabulary projection and softmax/sampling) are also optimized. Importantly, this bottleneck is not fundamental: more efficient CUDA/Triton implementations for the output projection and softmax/sampling exist (e.g., fused projection--softmax/loss operators as in Liger-Kernel~\cite{hsu2025ligerkernel}, and highly optimized inference kernels in serving stacks such as NVIDIA TensorRT-LLM~\cite{nvidia_tensorrtllm_docs} and FlashInfer~\cite{ye2025flashinfer0}). Leveraging such kernels is orthogonal to our scheduling method and can both increase the absolute speedups and bring wall-clock gains closer to FLOPs-based predictions."""
    masked, placeholders = parser.mask_latex(text)
    assert r"\ref{tab:scaling_steps}" not in masked
    assert r"\approx 81.6\%" not in masked
    assert r"\cite{hsu2025ligerkernel}" not in masked
    unmasked = parser.unmask_latex(masked, placeholders)
    assert unmasked == text

def test_realworld_display_math():
    parser = LatexParser()
    text = r"""\noindent\textbf{A simple model.}
If the end-to-end runtime decomposes as $T \approx T_{\text{out}} + T_{\text{blocks}}$, and only $T_{\text{blocks}}$ scales with depth, then the attainable speedup from reducing depth is limited by the fraction of time spent outside the blocks. Writing $\alpha \coloneqq T_{\text{out}}/T$, the maximum possible speedup satisfies
\begin{equation}
\mathrm{speedup} \;\le\; \frac{1}{1-\alpha}.
\label{eq:speedup}
\end{equation}
"""
    masked, placeholders = parser.mask_latex(text)
    assert r"\begin{equation}" not in masked
    assert r"\end{equation}" not in masked
    assert r"\mathrm{speedup}" not in masked # should be inside math
    assert r"\le" not in masked
    assert r"\alpha" not in masked
    unmasked = parser.unmask_latex(masked, placeholders)
    assert unmasked == text

def test_realworld_figure_env():
    parser = LatexParser()
    text = r"""The result is presented in Figure~\ref{fig:loss_diff}. Prior work on continuous image diffusion often reports a monotonic trend across timesteps~\cite{pan_t-stitch_2024,zhao_dydit_2025}. In contrast, we observe a clear peak in the middle of the trajectory, indicating maximal disagreement between light and heavy models at intermediate noise levels.

\begin{figure}
    \centering
    \includegraphics[width=1\linewidth]{figures/model_loss_similarity.pdf}
    \caption{Mean absolute difference in masked-token cross-entropy between each light model and the heavy 12-block baseline across timesteps. Each curve compares one light model to the baseline, evaluated on the same corrupted inputs $z_t$. Lower values indicate higher similarity.}
    \label{fig:loss_diff}
\end{figure}
"""
    masked, placeholders = parser.mask_latex(text)
    assert r"\begin{figure}" not in masked
    assert r"\includegraphics" not in masked
    assert r"\caption" not in masked
    assert r"figures/model_loss_similarity.pdf" not in masked
    unmasked = parser.unmask_latex(masked, placeholders)
    assert unmasked == text
