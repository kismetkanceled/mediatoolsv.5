import subprocess
import shutil
import os
import json

def get_pandoc_bin():
    return shutil.which('pandoc') or 'pandoc'

def get_pdftotext_bin():
    return shutil.which('pdftotext') or 'pdftotext'

def convert_document(input_path, output_path, output_format):
    """
    Convert documents.
    - If input is PDF -> Uses pdftotext to extract text.
    - If input is Text/Office -> Uses Pandoc with Mermaid support via Chromium.
    """
    
    # --- CASE 1: INPUT IS PDF (Extraction) ---
    if input_path.lower().endswith('.pdf'):
        if output_format not in ['txt', 'md']:
            raise ValueError("PDF input can only be converted to TXT or MD (Markdown)")
            
        # Use pdftotext to extract structure (-layout preserves visual layout)
        cmd = [get_pdftotext_bin(), '-layout', input_path, output_path]
        try:
            subprocess.run(cmd, check=True)
            return output_path
        except subprocess.CalledProcessError as e:
            print(f"PDF Extraction failed: {e}")
            raise e

    # --- CASE 2: STANDARD CONVERSION (Pandoc) ---

    # 1. Smart Auto-detect Chromium Path (Works on Termux, Docker, and Linux)
    chromium_path = shutil.which('chromium') or \
                    shutil.which('chromium-browser') or \
                    "/usr/bin/chromium" or \
                    "/data/data/com.termux/files/usr/bin/chromium"
    
    # 2. Create Puppeteer config object
    puppeteer_config = {
        "executablePath": chromium_path,
        "args": ["--no-sandbox", "--disable-setuid-sandbox"]
    }
    
    # 3. Write config to file (REQUIRED for mermaid-filter)
    config_path = os.path.join(os.getcwd(), 'puppeteer-config.json')
    with open(config_path, 'w') as f:
        json.dump(puppeteer_config, f)

    # 4. Build Pandoc Command
    cmd = [get_pandoc_bin(), input_path, '-o', output_path]
    
    # Enable Mermaid filter for Markdown inputs
    if input_path.lower().endswith('.md'):
        if shutil.which('mermaid-filter'):
            cmd.extend(['--filter', 'mermaid-filter'])
    
    # PDF generation flags (Outputting TO PDF)
    if output_format == 'pdf':
        cmd.extend(['--pdf-engine=pdflatex'])
        cmd.extend(['-V', 'geometry:margin=1in'])
        
    try:
        subprocess.run(cmd, check=True)
    except subprocess.CalledProcessError as e:
        print(f"Conversion failed: {e}")
        if os.path.exists(output_path):
            os.remove(output_path)
        raise e
        
    return output_path
