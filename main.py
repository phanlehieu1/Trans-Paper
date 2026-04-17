import argparse
import os
import logging
from pathlib import Path
import json

from src.flattener import flatten
from src.latex_parser import LatexParser
from src.chunker import chunk_text
from src.translator import Translator
from src.auto_fixer import AutoFixer

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger("Trans-Paper")

def main():
    parser = argparse.ArgumentParser(description="Trans-Paper: Translate arXiv LaTeX to Vietnamese.")
    parser.add_argument("input_file", help="Path to the main .tex file to translate")
    parser.add_argument("--output_dir", default="output", help="Directory to save the translated outputs")
    parser.add_argument("--max_tokens", type=int, default=3000, help="Max tokens per chunk")
    parser.add_argument("--skip-compile", action="store_true", help="Skip compilation and auto-fixing steps")
    args = parser.parse_args()

    input_path = Path(args.input_file)
    if not input_path.exists():
        logger.error(f"Input file not found: {input_path}")
        return

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Generate output file names
    base_name = input_path.stem
    flattened_tex_path = output_dir / f"{base_name}_flattened.tex"
    translated_tex_path = output_dir / f"{base_name}_vi.tex"
    
    logger.info("=== PHASE 1: Flattening ===")
    flattened_text, source_map = flatten(input_path)
    with open(flattened_tex_path, "w", encoding="utf-8") as f:
        f.write(flattened_text)
    logger.info(f"Flattened LaTeX saved to {flattened_tex_path}")

    logger.info("=== PHASE 2: Masking ===")
    masker = LatexParser()
    masked_text, placeholder_map = masker.mask_latex(flattened_text)
    logger.info(f"Masked text length: {len(masked_text)} characters")

    logger.info("=== PHASE 3: Chunking & Translating ===")
    chunks = chunk_text(masked_text, max_tokens=args.max_tokens)
    logger.info(f"Split into {len(chunks)} chunks.")

    translator = Translator()
    translated_chunks = []

    for i, chunk in enumerate(chunks):
        logger.info(f"Translating chunk {i+1}/{len(chunks)}...")
        try:
            vi_chunk = translator.translate(chunk)
            translated_chunks.append(vi_chunk)
        except Exception as e:
            logger.error(f"Translation failed on chunk {i+1}: {e}")
            logger.warning("Using original chunk as fallback.")
            translated_chunks.append(chunk)

    joined_vi_text = "\n\n".join(translated_chunks)

    logger.info("=== PHASE 4: Unmasking ===")
    unmasked_vi_text = masker.unmask_latex(joined_vi_text, placeholder_map)
    
    # Inject Vietnamese package support if not present
    if r"\usepackage[utf8]{vietnam}" not in unmasked_vi_text and r"\usepackage{vietnam}" not in unmasked_vi_text:
        # Simple injection right after \documentclass
        # Find the end of \documentclass{...} and inject after it
        import re
        unmasked_vi_text = re.sub(
            r"(\\documentclass[^}]+\})",
            r"\1\n\\usepackage[utf8]{vietnam}",
            unmasked_vi_text,
            count=1
        )
    
    with open(translated_tex_path, "w", encoding="utf-8") as f:
        f.write(unmasked_vi_text)
    logger.info(f"Translated LaTeX saved to {translated_tex_path}")

    if not args.skip_compile:
        logger.info("=== PHASE 5: Compile & Auto-Fix ===")
        auto_fixer = AutoFixer(max_iterations=15)
        success = auto_fixer.fix_file(translated_tex_path)
        
        if success:
            logger.info("🎉 Translation and compilation finished successfully!")
            logger.info(f"Check the PDF at: {translated_tex_path.with_suffix('.pdf')}")
        else:
            logger.error("❌ Compilation failed even after auto-fixing. Manual intervention may be required.")
            logger.info(f"Check the broken TeX at: {translated_tex_path}")
    else:
        logger.info("🎉 Translation finished successfully! Skipping compilation.")

if __name__ == "__main__":
    main()
