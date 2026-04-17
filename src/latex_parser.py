import re
import logging
from pylatexenc.latexwalker import LatexWalker, LatexMathNode, LatexEnvironmentNode, LatexMacroNode

logger = logging.getLogger(__name__)

class LatexParser:
    def __init__(self):
        # Define macros that should be masked entirely (including their arguments)
        self.target_macros = {'cite', 'ref', 'includegraphics', 'label', 'url', 'href'}
        
        # Environments that should be entirely masked (no text translation inside)
        self.math_envs = {
            'equation', 'equation*', 'align', 'align*', 'eqnarray', 'eqnarray*', 
            'math', 'displaymath', 'gather', 'gather*', 'multline', 'multline*'
        }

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

        # Use pylatexenc default mode. The previous tolerate_error flag is not recognized
        # in the current version of pylatexenc.
        walker = LatexWalker(text)
        try:
            nodes, _, _ = walker.get_latex_nodes()
        except Exception as e:
            # Fallback if extremely broken
            logger.warning(f"Failed to parse LaTeX AST: {e}")
            nodes = []

        replacements = []

        def traverse(node_list):
            nonlocal env_counter, math_counter, cmd_counter
            if not node_list:
                return

            for node in node_list:
                # 1. Mask Environment Nodes (\begin{...} ... \end{...})
                if isinstance(node, LatexEnvironmentNode):
                    env_name = node.environmentname
                    if env_name in self.math_envs:
                        # Mask the entire environment (equation, align, etc.)
                        placeholder = f"[[ENV_{env_counter}]]"
                        env_counter += 1
                        replacements.append((node.pos, node.pos + node.len, placeholder))
                        continue  # Do not traverse children
                    else:
                        # For text environments (abstract, figure, itemize, etc.),
                        # only mask the \begin{} and \end{} tags to allow the inner text
                        # to be translated.
                        
                        # length of \begin{env_name}
                        begin_len = 8 + len(env_name) 
                        begin_placeholder = f"[[BEGIN_{env_name}_{env_counter}]]"
                        replacements.append((node.pos, node.pos + begin_len, begin_placeholder))
                        
                        # length of \end{env_name}
                        end_len = 6 + len(env_name)
                        end_pos = node.pos + node.len - end_len
                        end_placeholder = f"[[END_{env_name}_{env_counter}]]"
                        replacements.append((end_pos, end_pos + end_len, end_placeholder))
                        
                        env_counter += 1
                        
                        # Continue traversing to mask internal math or macros
                        if hasattr(node, 'nodelist') and node.nodelist:
                            traverse(node.nodelist)
                        continue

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
