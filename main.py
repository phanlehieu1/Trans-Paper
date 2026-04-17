import argparse
import os
import logging
from pathlib import Path

# Fix import to use the module function instead of a class
from src.arxiv_downloader import download_and_extract
from src.latex_parser import LatexParser
from src.chunker import chunk_text
from src.translator import Translator

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def process_file(file_path: str, output_dir: str):
    logger.info(f"Processing file: {file_path}")
    
    with open(file_path, "r", encoding="utf-8") as f:
        original_text = f.read()

    # Initialize modules
    parser = LatexParser()
    translator = Translator()

    # Step 1: Mask
    logger.info("Masking LaTeX syntax...")
    masked_text, mapping = parser.mask_latex(original_text)

    # Step 2: Chunk
    logger.info("Chunking text...")
    # Giữ max_tokens nhỏ một chút để dễ test, hoặc tuỳ chỉnh theo limit của mô hình
    chunks = chunk_text(masked_text, max_tokens=1500)
    logger.info(f"Split into {len(chunks)} chunks.")

    # Step 3: Translate
    translated_chunks = []
    for i, chunk in enumerate(chunks, 1):
        logger.info(f"Translating chunk {i}/{len(chunks)}...")
        try:
            # Check if this is an empty string or just whitespace
            if not chunk.strip():
                translated_chunks.append(chunk)
                continue
                
            translated_chunk = translator.translate(chunk)
            translated_chunks.append(translated_chunk)
            logger.info(f"Chunk {i} translated successfully.")
        except Exception as e:
            logger.error(f"Failed to translate chunk {i}: {e}")
            logger.info("Using original masked chunk as fallback.")
            translated_chunks.append(chunk)

    # Step 4: Combine & Unmask
    logger.info("Combining and unmasking translated chunks...")
    joined_translated_masked = "".join(translated_chunks) # Using "" instead of "\n\n" because chunks already include the delimiters from chunker.py
    final_text = parser.unmask_latex(joined_translated_masked, mapping)

    # Save output
    os.makedirs(output_dir, exist_ok=True)
    filename = Path(file_path).name
    out_file = os.path.join(output_dir, f"vi_{filename}")
    
    with open(out_file, "w", encoding="utf-8") as f:
        f.write(final_text)
        
    logger.info(f"Translation complete! Output saved to: {out_file}")


def main():
    parser = argparse.ArgumentParser(description="Trans-Paper: Arxiv Translation Auto-Agent")
    parser.add_argument("--id", type=str, help="Arxiv ID to download and translate")
    parser.add_argument("--file", type=str, help="Local LaTeX file path to translate")
    parser.add_argument("--out", type=str, default="output", help="Output directory")

    args = parser.parse_args()

    if not args.id and not args.file:
        logger.error("Must provide either --id or --file")
        return

    if args.file:
        process_file(args.file, args.out)
    elif args.id:
        logger.info(f"Downloading Arxiv ID: {args.id}")
        source_dir = download_and_extract(args.id, base_output_dir="downloads")
        
        # Tìm file .tex chính (thường là main.tex hoặc có tên trùng với ID)
        tex_files = list(Path(source_dir).glob("*.tex"))
        if not tex_files:
            logger.error("No .tex files found in the downloaded source.")
            return
            
        # Ưu tiên main.tex
        main_tex = next((f for f in tex_files if f.name.lower() == "main.tex"), tex_files[0])
        process_file(str(main_tex), args.out)

if __name__ == "__main__":
    main()
