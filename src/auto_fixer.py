import os
import re
import subprocess
import logging
from pathlib import Path
from typing import Optional, Tuple, List
from openai import OpenAI

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class AutoFixer:
    """
    A module to automatically fix LaTeX compilation errors by leveraging an LLM.
    It reads the xelatex log, extracts the error and context, and asks the LLM for a patch.
    """

    DEFAULT_BASE_URL = "http://localhost:20128/v1"
    DEFAULT_MODEL = "minimax-m2.5" # Change to a working model on the local proxy

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None, model: Optional[str] = None, max_iterations: int = 15):
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "dummy-key")
        self.base_url = base_url or os.environ.get("OPENAI_BASE_URL", self.DEFAULT_BASE_URL)
        self.model = model or os.environ.get("AUTOFIXER_MODEL", self.DEFAULT_MODEL)
        self.max_iterations = max_iterations

        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )

    def run_xelatex(self, tex_file: Path) -> Tuple[bool, str, str]:
        """Runs xelatex on the given tex file and returns (success, stdout, log_content)."""
        logger.info(f"Running xelatex on {tex_file.name}...")
        result = subprocess.run(
            ['xelatex', '-interaction=nonstopmode', '-halt-on-error', tex_file.name],
            cwd=tex_file.parent,
            capture_output=True,
            text=True,
            encoding='utf-8',
            errors='replace'
        )

        log_file = tex_file.with_suffix('.log')
        log_content = ""
        if log_file.exists():
            with open(log_file, 'r', encoding='utf-8', errors='replace') as f:
                log_content = f.read()

        success = result.returncode == 0
        return success, result.stdout, log_content

    def extract_first_error(self, log_content: str) -> Optional[Tuple[int, str]]:
        """
        Parses the LaTeX log to find the first error message and its line number.
        Returns a tuple of (line_number, error_message) or None.
        """
        lines = log_content.splitlines()

        error_msg = []
        line_num = -1
        in_error = False

        for i, line in enumerate(lines):
            if line.startswith('! '):
                in_error = True
                error_msg.append(line)

                # Look ahead for the line number (e.g., l.123)
                for j in range(i + 1, min(i + 10, len(lines))):
                    error_msg.append(lines[j])
                    match = re.search(r'^l\.(\d+)', lines[j])
                    if match:
                        line_num = int(match.group(1))
                        break
                break

        if in_error and line_num != -1:
            return line_num, "\n".join(error_msg)

        return None

    def get_context(self, tex_lines: List[str], line_num: int, context_lines: int = 15) -> Tuple[int, int, str]:
        """Extracts lines around the error line number (1-indexed). Returns start_idx, end_idx, context_text."""
        target_idx = line_num - 1
        start_idx = max(0, target_idx - context_lines)
        end_idx = min(len(tex_lines), target_idx + context_lines + 1)

        context_text = "\n".join(tex_lines[start_idx:end_idx])
        return start_idx, end_idx, context_text

    def ask_llm_for_fix(self, error_msg: str, context_text: str) -> str:
        """Sends the error and context to the LLM to get a fixed LaTeX snippet."""
        system_prompt = (
            "You are an expert LaTeX developer and debugger. "
            "You will be given a compilation error from xelatex and the surrounding source code. "
            "Your task is to fix the LaTeX syntax error in the source code. "
            "IMPORTANT RULES:\n"
            "1. Return ONLY the corrected version of the provided source code, exactly matching the start and end of the snippet.\n"
            "2. Do NOT add any markdown formatting (no ```latex). Do NOT add explanations.\n"
            "3. Ensure the output can be blindly string-replaced into the file.\n"
            "4. Often the LLM translation drops curly braces like `\\newtheorem proposition[theorem]{Mệnh đề}` instead of `\\newtheorem{proposition}[theorem]{Mệnh đề}`.\n"
            "5. Often the LLM translates macro arguments that shouldn't be translated (e.g. `\\caption{...}` might be broken or run into next lines).\n"
            "6. Preserve Vietnamese text!"
        )

        user_prompt = f"Error from xelatex:\n{error_msg}\n\nContext Source Code:\n{context_text}"

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.0
            )

            fixed_text = response.choices[0].message.content.strip()

            # Clean up if LLM stubbornly added markdown code blocks
            if fixed_text.startswith("```"):
                lines = fixed_text.splitlines()
                if lines[0].startswith("```"): lines = lines[1:]
                if lines and lines[-1].startswith("```"): lines = lines[:-1]
                fixed_text = "\n".join(lines).strip()

            return fixed_text

        except Exception as e:
            logger.error(f"Failed to get fix from LLM: {str(e)}")
            return ""

    def fix_file(self, tex_file: str | Path) -> bool:
        """Runs the self-correction loop up to max_iterations. Returns True if compilation succeeds."""
        tex_file = Path(tex_file)

        for iteration in range(1, self.max_iterations + 1):
            logger.info(f"--- Compilation Iteration {iteration}/{self.max_iterations} ---")
            success, stdout, log_content = self.run_xelatex(tex_file)

            if success:
                logger.info(f"Compilation succeeded on iteration {iteration}!")
                return True

            error_info = self.extract_first_error(log_content)
            if not error_info:
                logger.error("Compilation failed, but could not extract a specific error line from the log.")
                with open(tex_file.with_name("error_debug.log"), "w", encoding="utf-8") as f:
                    f.write(log_content)
                logger.info(f"Log dumped to {tex_file.with_name('error_debug.log')}")
                return False

            line_num, error_msg = error_info

            # Read the current file contents
            with open(tex_file, 'r', encoding='utf-8') as f:
                tex_lines = f.read().splitlines()

            logger.warning(f"Found error at line {line_num}: {error_msg.splitlines()[0]}")

            start_idx, end_idx, context_text = self.get_context(tex_lines, line_num)

            # Get fixed context from LLM
            fixed_context = self.ask_llm_for_fix(error_msg, context_text)

            if not fixed_context:
                logger.error("LLM failed to return a fix. Aborting.")
                return False

            if fixed_context == context_text:
                logger.error("LLM returned the exact same text. The error was not fixed. Expanding context window...")
                # Try again with a larger context window?
                start_idx, end_idx, context_text = self.get_context(tex_lines, line_num, context_lines=30)
                fixed_context = self.ask_llm_for_fix(error_msg, context_text)
                if fixed_context == context_text:
                    logger.error("LLM still returned the same text. Aborting to avoid infinite loop.")
                    return False

            # Replace the old lines with the new ones
            logger.info(f"Applying fix to {tex_file.name} lines {start_idx+1} to {end_idx}...")
            fixed_lines = fixed_context.splitlines()
            tex_lines = tex_lines[:start_idx] + fixed_lines + tex_lines[end_idx:]

            # Write back to the file
            with open(tex_file, 'w', encoding='utf-8') as f:
                f.write("\n".join(tex_lines) + "\n")

        logger.error(f"Failed to compile successfully after {self.max_iterations} iterations.")
        return False

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        target = sys.argv[1]
        fixer = AutoFixer()
        success = fixer.fix_file(target)
        if success:
            sys.exit(0)
        else:
            sys.exit(1)
    else:
        print("Usage: python src/auto_fixer.py path/to/file.tex")
