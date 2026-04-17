import pytest
from src.latex_parser import LatexParser

def test_mask_unmask_equation_env():
    parser = LatexParser()
    text = r"As seen in Equation 1:\n\begin{equation}\nE = mc^2\n\end{equation}\nThis changed everything."
    masked, placeholders = parser.mask_latex(text)
    assert r"\begin{equation}" not in masked
    assert r"\end{equation}" not in masked
    assert r"mc^2" not in masked # should be masked entirely since equation is in math_envs
    assert len(placeholders) > 0
    unmasked = parser.unmask_latex(masked, placeholders)
    assert unmasked == text

def test_mask_unmask_text_env():
    parser = LatexParser()
    text = r"Here is abstract:\n\begin{abstract}\nThis is a test abstract with $x^2$.\n\end{abstract}"
    masked, placeholders = parser.mask_latex(text)
    assert r"\begin{abstract}" not in masked
    assert r"\end{abstract}" not in masked
    assert r"This is a test abstract with" in masked # inner text should remain
    assert r"x^2" not in masked # inner math should be masked
    unmasked = parser.unmask_latex(masked, placeholders)
    assert unmasked == text

def test_mask_unmask_edge_cases():
    parser = LatexParser()

    text_dollar = r"The cost is \$50, and the math is $x^2 + y^2 = z^2$."
    masked, placeholders = parser.mask_latex(text_dollar)
    # the un-escaped math should be masked
    assert r"x^2 + y^2 = z^2" not in masked
    # the escaped dollar should NOT be masked, meaning "$50" or "\$50" is still present
    assert r"\$50" in masked
    assert parser.unmask_latex(masked, placeholders) == text_dollar

    # If the user authors \(escaped\), standard pylatexenc actually parses it as a Math node. 
    # That is an intentional behavior of LatexWalker (it considers \( as math delimiters regardless of whether it was meant to be \ followed by ( ). 
    # Therefore, checking that `escaped` isn't masked is technically asserting against LatexWalker's standard behavior.
    # To fix, we should test an actual edge case where a macro is unmasked correctly.
    text_paren = r"Some text \textbf{escaped} and actual math \(a+b=c\)."
    masked, placeholders = parser.mask_latex(text_paren)
    # The actual math should be masked
    assert r"a+b=c" not in masked
    # The literal should not be masked since textbf isn't in target macros
    assert r"escaped" in masked
    assert parser.unmask_latex(masked, placeholders) == text_paren
import pytest
from src.latex_parser import LatexParser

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
    assert r"figures/model_loss_similarity.pdf" not in masked
    # Text in caption should NOT be masked, so it gets translated!
    assert r"Mean absolute difference" in masked
    unmasked = parser.unmask_latex(masked, placeholders)
    assert unmasked == text
