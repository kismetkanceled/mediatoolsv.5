import subprocess
import json
import shutil

def get_ffprobe_bin():
    return shutil.which('ffprobe') or 'ffprobe'

def get_media_info(filepath):
    """Returns dict with width, height, duration, bitrate, etc."""
    cmd = [
        get_ffprobe_bin(),
        '-v', 'quiet',
        '-print_format', 'json',
        '-show_format',
        '-show_streams',
        filepath
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        data = json.loads(result.stdout)
        
        info = {
            'width': 0, 'height': 0, 'duration': 0.0, 
            'bitrate': 0, 'codec': 'unknown'
        }
        
        # Get duration from container
        if 'format' in data:
            info['duration'] = float(data['format'].get('duration', 0))
            info['bitrate'] = int(data['format'].get('bit_rate', 0))
            
        # Get video stream details
        for stream in data.get('streams', []):
            if stream['codec_type'] == 'video':
                info['width'] = int(stream.get('width', 0))
                info['height'] = int(stream.get('height', 0))
                info['codec'] = stream.get('codec_name', 'unknown')
                break
                
        return info
    except Exception as e:
        print(f"Error probing file: {e}")
        return None
