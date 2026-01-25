import subprocess
import os
import shutil
import yt_dlp
from config.config_loader import config

def get_ffmpeg_bin():
    """Get ffmpeg binary path, with fallback to common locations"""
    ffmpeg = config.get('ffmpeg.binary', 'ffmpeg')
    # If it's just 'ffmpeg', try to find the full path
    if ffmpeg == 'ffmpeg':
        for path in ['/usr/bin/ffmpeg', '/usr/local/bin/ffmpeg', '/opt/homebrew/bin/ffmpeg']:
            if os.path.exists(path):
                return path
    return ffmpeg

def generate_thumbnail(input_path, output_path, timestamp='00:00:05'):
    ext = os.path.splitext(input_path)[1].lower()
    is_image = ext in ['.jpg', '.jpeg', '.png', '.webp', '.bmp', '.gif']
    
    cmd = [
        get_ffmpeg_bin(), '-y', 
        '-ss', timestamp, 
        '-i', input_path,
        '-vframes', '1',
        '-q:v', '2',
        '-pix_fmt', 'yuvj420p', 
        output_path
    ]
    
    if is_image:
        cmd = [
            get_ffmpeg_bin(), '-y',
            '-i', input_path,
            '-vframes', '1',
            '-q:v', '2',
            '-pix_fmt', 'yuvj420p',
            output_path
        ]

    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    except subprocess.CalledProcessError:
        if not is_image:
            cmd[3] = '00:00:00' 
            try:
                subprocess.run(cmd, check=True, stderr=subprocess.PIPE)
            except subprocess.CalledProcessError as e:
                print(f"Thumbnail generation failed: {e.stderr.decode()}")
                # Don't raise, just fail silently for thumb
                pass

def compress_video(input_path, output_path, preset='balanced'):
    cmd = [get_ffmpeg_bin(), '-y', '-i', input_path, '-c:v', 'libx264', '-c:a', 'aac']
    if preset == 'balanced':
        cmd.extend(['-crf', '23', '-preset', 'medium'])
    elif preset == 'compact':
        cmd.extend(['-crf', '28', '-preset', 'fast'])
    elif preset == 'extreme':
        cmd.extend(['-c:v', 'libx265', '-crf', '32', '-preset', 'fast', '-tag:v', 'hvc1'])
    cmd.append(output_path)
    subprocess.run(cmd, check=True)
    return output_path

def crop_video(input_path, output_path, x, y, w, h):
    filter_str = f"crop={w}:{h}:{x}:{y}"
    cmd = [get_ffmpeg_bin(), '-y', '-i', input_path, '-vf', filter_str, '-c:v', 'libx264', '-crf', '23', '-c:a', 'copy', output_path]
    subprocess.run(cmd, check=True)
    return output_path

def resize_video(input_path, output_path, target_height):
    filter_str = f"scale=-2:{target_height}"
    cmd = [get_ffmpeg_bin(), '-y', '-i', input_path, '-vf', filter_str, '-c:v', 'libx264', '-crf', '23', '-c:a', 'aac', output_path]
    subprocess.run(cmd, check=True)
    return output_path

def trim_video(input_path, output_path, start_time, end_time):
    """Trim video from start_time to end_time (format: HH:MM:SS or seconds)"""
    cmd = [get_ffmpeg_bin(), '-y', '-i', input_path, '-ss', str(start_time), '-to', str(end_time),
           '-c:v', 'libx264', '-crf', '23', '-c:a', 'aac', output_path]
    subprocess.run(cmd, check=True)
    return output_path

def join_videos(input_paths, output_path):
    """Join multiple videos into one"""
    # Create temp file list
    import tempfile
    with tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False) as f:
        for path in input_paths:
            f.write(f"file '{path}'\n")
        list_file = f.name

    try:
        cmd = [get_ffmpeg_bin(), '-y', '-f', 'concat', '-safe', '0', '-i', list_file,
               '-c:v', 'libx264', '-crf', '23', '-c:a', 'aac', output_path]
        subprocess.run(cmd, check=True)
    finally:
        os.remove(list_file)

    return output_path

def convert_video(input_path, output_path, output_format='mp4', codec=None):
    """Convert video to different format"""
    # Select appropriate codec based on output format
    format_codecs = {
        'mp4': ('libx264', 'aac'),
        'webm': ('libvpx-vp9', 'libopus'),
        'mkv': ('libx264', 'aac'),
        'avi': ('mpeg4', 'mp3'),
        'mov': ('libx264', 'aac'),
    }
    ext = os.path.splitext(output_path)[1].lower().lstrip('.')
    video_codec, audio_codec = format_codecs.get(ext, ('libx264', 'aac'))
    if codec:
        video_codec = codec

    cmd = [get_ffmpeg_bin(), '-y', '-i', input_path, '-c:v', video_codec]
    if video_codec == 'libvpx-vp9':
        cmd.extend(['-b:v', '1M'])  # VP9 needs bitrate
    else:
        cmd.extend(['-crf', '23'])
    cmd.extend(['-c:a', audio_codec, output_path])
    subprocess.run(cmd, check=True)
    return output_path

def download_youtube(url, username=None, password=None, cookie_file=None):
    save_path = os.path.join(os.path.expanduser(config.get('storage.paths.base')), 'files/imported')
    
    ydl_opts = {
        'outtmpl': f'{save_path}/%(title)s_%(id)s.%(ext)s',
        'format': config.get('tools.ytdlp.default_format'),
        'quiet': True,
        'restrictfilenames': True,
        'ignoreerrors': True
    }

    # Add Authentication
    if username and password:
        ydl_opts['username'] = username
        ydl_opts['password'] = password
    
    # Add Cookies
    if cookie_file and os.path.exists(cookie_file):
        ydl_opts['cookiefile'] = cookie_file

    print(f"Starting download: {url} (Auth: {'Yes' if username else 'No'}, Cookies: {'Yes' if cookie_file else 'No'})")

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)
            # Cleanup cookie file after use if it's a temp one
            if cookie_file and 'temp_cookies' in cookie_file:
                try: os.remove(cookie_file)
                except: pass
            return filename
    except Exception as e:
        print(f"Download Error: {e}")
        raise e
