# Trans-Paper: Arxiv Translation Auto-Agent

## Project Overview
Công cụ tự động hóa dịch các bài báo khoa học từ Arxiv (source LaTeX) sang tiếng Việt. Mục tiêu là giữ nguyên toàn bộ định dạng, công thức toán học, bảng biểu, hình ảnh và tự động compile ra file PDF hoàn chỉnh.

## Tech Stack (Dự kiến)
- **Ngôn ngữ**: Python 3.10+
- **Xử lý LaTeX**: `TexSoup` hoặc `pylatexenc` kết hợp Regex.
- **LLM**: 
  - *Main Translator*: Claude 4.6 Sonnet (Tuân thủ format LaTeX xuất sắc, chi phí tối ưu) hoặc Gemini 3.1 Pro (Context lớn).
  - *Auto-Fixer / Fallback*: Claude 4.7 Opus (Dùng để suy luận sửa lỗi compile phức tạp).
- **Trình biên dịch**: `xelatex` (yêu cầu cài đặt TeX Live / MiKTeX trên máy) để hỗ trợ tốt font Unicode/Tiếng Việt.

## Development Guidelines
1. **Chiến lược Masking (Bảo vệ syntax)**: 
   - Không gửi nguyên file LaTeX thô cho LLM. 
   - Thay thế các khối công thức toán (`$...$`, `\begin{equation}`...), trích dẫn (`\cite{}`), và lệnh định dạng bằng các placeholder (ví dụ: `[[MATH_1]]`, `[[CITE_2]]`) trước khi dịch.
   - Sau khi có kết quả tiếng Việt, map các placeholder trở lại.
2. **Xử lý Chunking**:
   - Chia văn bản theo đoạn văn (paragraph) hoặc các section. 
   - Tuyệt đối không cắt ngang câu hoặc cắt giữa một environment của LaTeX.
3. **Compile & Auto-Fix**:
   - Tự động inject `\usepackage[utf8]{vietnam}` vào preamble nếu chưa có.
   - Bắt lỗi từ stdout/stderr của `xelatex`. Nếu có lỗi (ví dụ thiếu ngoặc `}`), trích xuất dòng bị lỗi và gửi lại cho LLM để tự động sửa (Self-Correction Loop).

## Commands / Scripts
- Chạy pipeline trên một file .tex có sẵn: `python main.py <path/to/main.tex>`
- Tùy chọn `--output_dir` (mặc định là `output`), `--skip-compile` (để bỏ qua auto-fix)
