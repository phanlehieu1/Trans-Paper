import re
from pylatexenc.latexwalker import LatexWalker, LatexMathNode, LatexEnvironmentNode, LatexMacroNode

class LatexParser:
    def __init__(self):
        # Define macros that should be masked entirely (including their arguments)
        self.target_macros = {'cite', 'ref', 'includegraphics', 'label'}

    def mask_latex(self, text: str) -> tuple[str, dict]:
        """
        Masks LaTeX environments, math formulas, and specific commands with placeholders
        using Abstract Syntax Tree (AST) parsing via pylatexenc.
        Returns the masked text and a dictionary mapping placeholders to original strings.
        """
        mapping = {}
        env_counter = 1
        math_counter = 1
        cmd_counter = 1

        # error_mode='none' is used instead of tolerate_errors=True in newer versions of pylatexenc
        walker = LatexWalker(text, tolerate_error=True)
        try:
            nodes, _, _ = walker.get_latex_nodes()
        except Exception:
            # Fallback if extremely broken
            nodes = []

        replacements = []

        def traverse(node_list):
            nonlocal env_counter, math_counter, cmd_counter
            if not node_list:
                return

            for node in node_list:
                # 1. Mask Environment Nodes (\begin{...} ... \end{...})
                # Do this first since math nodes can be inside environments, but we want to mask the whole environment if possible
                if isinstance(node, LatexEnvironmentNode):
                    placeholder = f"[[ENV_{env_counter}]]"
                    env_counter += 1
                    replacements.append((node.pos, node.pos + node.len, placeholder))
                    continue  # Do not traverse children of a masked node

                # 2. Mask Math Nodes ($...$, $$...$$, \(...\), \[...\])
                elif isinstance(node, LatexMathNode):
                    placeholder = f"[[MATH_{math_counter}]]"
                    math_counter += 1
                    replacements.append((node.pos, node.pos + node.len, placeholder))
                    continue

                # 3. Mask Specific Macro Nodes (\cite{}, \ref{}, etc.)
                elif isinstance(node, LatexMacroNode) and node.macroname in self.target_macros:
                    placeholder = f"[[CMD_{cmd_counter}]]"
                    cmd_counter += 1
                    replacements.append((node.pos, node.pos + node.len, placeholder))
                    continue

                # If not masked, recursively traverse its children to find inner nodes
                if hasattr(node, 'nodelist') and node.nodelist:
                    traverse(node.nodelist)

                # Check for macro arguments, because equations/math can be inside them
                if hasattr(node, 'nodeargd') and node.nodeargd and node.nodeargd.argnlist:
                    traverse(node.nodeargd.argnlist)

        traverse(nodes)

        # Apply replacements from end to start (reverse order) to maintain correct indices
        replacements.sort(key=lambda x: x[0], reverse=True)

        masked_text = text
        for start, end, placeholder in replacements:
            original = text[start:end]
            mapping[placeholder] = original
            masked_text = masked_text[:start] + placeholder + masked_text[end:]

        return masked_text, mapping

    def unmask_latex(self, masked_text: str, mapping: dict) -> str:
        """
        Restores the original LaTeX strings from the mapping into the masked text.
        """
        unmasked_text = masked_text
        for placeholder, original in mapping.items():
            unmasked_text = unmasked_text.replace(placeholder, original)
        return unmasked_text
