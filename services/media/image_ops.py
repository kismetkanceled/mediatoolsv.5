import subprocess
import shutil
import os

def get_magick_bin():
    # IMv7 prefers 'magick', fallback to 'convert'
    return shutil.which('magick') or shutil.which('convert') or 'convert'

def get_identify_bin():
    return shutil.which('identify') or 'identify'

def get_image_info(filepath):
    """Returns width, height, format"""
    cmd = [get_identify_bin(), '-format', '%w %h %m', filepath]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, check=True)
        parts = res.stdout.strip().split()
        if len(parts) >= 3:
            return {'width': int(parts[0]), 'height': int(parts[1]), 'format': parts[2].lower()}
        return None
    except:
        return None

def crop_image(input_path, output_path, x, y, w, h):
    """Crop image using ImageMagick."""
    crop_arg = f"{w}x{h}+{x}+{y}"
    cmd = [get_magick_bin(), input_path, '-crop', crop_arg, '+repage', output_path]
    subprocess.run(cmd, check=True)
    return output_path

def resize_image(input_path, output_path, percent):
    """Resize image by percentage."""
    cmd = [get_magick_bin(), input_path, '-resize', f"{percent}%", output_path]
    subprocess.run(cmd, check=True)
    return output_path

def convert_image(input_path, output_path, quality=100):
    """Convert format and adjust quality."""
    cmd = [get_magick_bin(), input_path, '-quality', str(quality), output_path]
    subprocess.run(cmd, check=True)
    return output_path
