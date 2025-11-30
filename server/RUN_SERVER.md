# How to Run the Flask Server

## Quick Start

### Option 1: Using Virtual Environment (Recommended)

1. **Navigate to the server directory:**
   ```bash
   cd server
   ```

2. **Create a virtual environment:**
   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment:**
   - **Windows (Git Bash/PowerShell):**
     ```bash
     venv\Scripts\activate
     ```
   - **Windows (Command Prompt):**
     ```bash
     venv\Scripts\activate.bat
     ```
   - **Linux/macOS:**
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

5. **Ensure you have a `.env` file with your OPENAI_API_KEY:**
   ```
   OPENAI_API_KEY=your_openai_api_key_here
   ```

6. **Run the server:**
   ```bash
   python main.py
   ```

   The server will start on `http://0.0.0.0:5000` (accessible at `http://localhost:5000`)

### Option 2: Without Virtual Environment

1. **Navigate to the server directory:**
   ```bash
   cd server
   ```

2. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

3. **Ensure you have a `.env` file with your OPENAI_API_KEY:**
   ```
   OPENAI_API_KEY=your_openai_api_key_here
   ```

4. **Run the server:**
   ```bash
   python main.py
   ```

## Prerequisites

- Python 3.11 or higher
- OPENAI_API_KEY in your `.env` file (get one from https://platform.openai.com/api-keys)
- Required files:
  - `med_vector_db/vector_index.faiss`
  - `med_vector_db/metadata.json`
  - `medical_data/*.pdf` files

## Model Configuration

The server uses OpenAI's `gpt-4o-mini` model by default (cost-effective). You can change it in `main.py` line 132 to:
- `"gpt-4o-mini"` (default, cost-effective)
- `"gpt-4"` (more powerful, more expensive)
- `"gpt-3.5-turbo"` (faster, cheaper)

## Troubleshooting

- **ModuleNotFoundError**: Make sure all dependencies are installed with `pip install -r requirements.txt`
- **CUDA errors**: The code will automatically use CPU if CUDA is not available
- **Port already in use**: Change the port in `main.py` (line 211) from `5000` to another port

