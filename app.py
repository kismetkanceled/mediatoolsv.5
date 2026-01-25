"""
GenieHelper Media Hub - Flask Application
Routes for convert, resize, crop, compress, download operations
"""
import os
import uuid
import logging
import glob
import subprocess
import json
import threading
import time
from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for, Response
from werkzeug.utils import secure_filename

from config.config_loader import config
from services.database import init_db, get_db_connection
from services.file_manager import FileManager
from services.media.image_ops import crop_image, resize_image, convert_image, get_image_info
from services.media.video_ops import compress_video, crop_video, resize_video, download_youtube, trim_video, join_videos, convert_video
from services.media.media_info import get_media_info
from services.media.doc_ops import convert_document
import yt_dlp

# Initialize Flask app
app = Flask(__name__)
app.secret_key = config.get('app.secret_key', 'change-me-in-production')
app.config['MAX_CONTENT_LENGTH'] = int(config.get('storage.max_upload_mb', 500)) * 1024 * 1024

# Setup logging
logging.basicConfig(
    level=getattr(logging, config.get('logging.level', 'INFO')),
    format=config.get('logging.format', '%(asctime)s - %(levelname)s - %(message)s')
)
logger = logging.getLogger(__name__)

# Initialize database
init_db()

# File manager instance
file_manager = FileManager()

# Pipeline task tracking (in-memory for now, can be moved to Redis/DB later)
pipeline_tasks = {}
pipeline_lock = threading.Lock()

# Allowed extensions
ALLOWED_IMAGE_EXT = {'.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp', '.tiff'}
ALLOWED_VIDEO_EXT = {'.mp4', '.mkv', '.avi', '.mov', '.webm', '.flv', '.m4v'}
ALLOWED_DOC_EXT = {'.pdf', '.docx', '.doc', '.md', '.html', '.txt'}

# Picture formats for conversion
PICTURE_FORMATS = {
    'jpg': {'name': 'JPEG', 'desc': 'Best for photos, smaller size'},
    'png': {'name': 'PNG', 'desc': 'Best for graphics, transparency support'},
    'webp': {'name': 'WebP', 'desc': 'Modern format, best compression'},
    'gif': {'name': 'GIF', 'desc': 'For animations, limited colors'},
    'bmp': {'name': 'BMP', 'desc': 'Uncompressed, large files'}
}

# Compression presets
COMPRESSION_OPTIONS = [
    {'id': 'balanced', 'name': 'Balanced', 'desc': 'Good quality with moderate compression (CRF 23)'},
    {'id': 'compact', 'name': 'Compact', 'desc': 'Smaller file size, some quality loss (CRF 28)'},
    {'id': 'extreme', 'name': 'Extreme', 'desc': 'Minimum file size, noticeable quality loss (CRF 32)'}
]

# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def allowed_file(filename, allowed_ext):
    """Check if file extension is allowed"""
    return '.' in filename and os.path.splitext(filename)[1].lower() in allowed_ext

def get_upload_path():
    """Get the upload directory path"""
    base = os.path.expanduser(config.get('storage.paths.base', '.'))
    upload_dir = os.path.join(base, 'files', 'staging')
    os.makedirs(upload_dir, exist_ok=True)
    return upload_dir

def get_output_path():
    """Get the output directory path"""
    base = os.path.expanduser(config.get('storage.paths.base', '.'))
    output_dir = os.path.join(base, 'files', 'output')
    os.makedirs(output_dir, exist_ok=True)
    return output_dir

def save_uploaded_file(file):
    """Save uploaded file and return path"""
    if not file or file.filename == '':
        return None

    filename = secure_filename(file.filename)
    unique_name = f"{uuid.uuid4().hex[:8]}_{filename}"
    filepath = os.path.join(get_upload_path(), unique_name)
    file.save(filepath)
    return filepath

def get_dashboard_stats():
    """Get statistics for dashboard"""
    try:
        # Count files
        files_conn = get_db_connection('files')
        files_count = files_conn.execute('SELECT COUNT(*) FROM files').fetchone()[0]
        files_conn.close()
    except:
        files_count = 0

    try:
        # Count tasks
        tasks_conn = get_db_connection('tasks')
        tasks_count = tasks_conn.execute('SELECT COUNT(*) FROM tasks').fetchone()[0]
        pending_count = tasks_conn.execute("SELECT COUNT(*) FROM tasks WHERE status='pending'").fetchone()[0]
        tasks_conn.close()
    except:
        tasks_count = 0
        pending_count = 0

    # Count output files
    output_dir = get_output_path()
    try:
        outputs_count = len([f for f in os.listdir(output_dir) if os.path.isfile(os.path.join(output_dir, f))])
    except:
        outputs_count = 0

    return {
        'files': files_count,
        'tasks': tasks_count,
        'pending': pending_count,
        'outputs': outputs_count
    }

# ============================================================================
# MAIN ROUTES - Pages
# ============================================================================

@app.route('/')
def index():
    """Main workflow page"""
    return render_template('workflow.html')

@app.route('/dashboard')
def dashboard():
    """Dashboard / Hub page"""
    stats = get_dashboard_stats()
    try:
        return render_template('new/dashboard_interactive.html', stats=stats)
    except:
        return render_template('index.html', stats=stats)

@app.route('/queue')
def queue():
    """Queue management page"""
    return render_template('queue.html')

@app.route('/convert')
def convert():
    """Convert operation page"""
    return render_template('convert.html', picture_formats=PICTURE_FORMATS)

@app.route('/resize')
def resize():
    """Resize operation page"""
    return render_template('resize.html')

@app.route('/crop')
def crop():
    """Crop operation page"""
    return render_template('crop.html')

@app.route('/compress')
def compress():
    """Compress operation landing page - shows upload form"""
    # For landing page without a file, show the upload form
    return render_template('compress_upload.html', options=COMPRESSION_OPTIONS)

@app.route('/compress/<file_id>')
def compress_file(file_id):
    """Compress a specific file - shows compression options"""
    try:
        # Get file from database
        conn = get_db_connection('files')
        file_row = conn.execute('SELECT * FROM files WHERE id = ?', (file_id,)).fetchone()
        conn.close()

        if not file_row:
            return redirect(url_for('files'))

        file_data = dict(file_row)

        # Get media info
        info = get_media_info(file_data.get('path', ''))

        return render_template('compress.html',
                             file=file_data,
                             info=info or {'width': 0, 'height': 0},
                             options=COMPRESSION_OPTIONS)
    except Exception as e:
        logger.error(f"Compress file error: {e}")
        return redirect(url_for('files'))

@app.route('/download')
def download():
    """Download operation page"""
    return render_template('download.html')

@app.route('/files')
def files():
    """File browser page"""
    return render_template('files.html')

@app.route('/tasks')
def tasks():
    """Task queue page"""
    return render_template('tasks.html')

# ============================================================================
# CONVERT OPERATIONS
# ============================================================================

@app.route('/convert/image', methods=['POST'])
@app.route('/convert/picture', methods=['POST'])
def convert_image_route():
    """Convert image format - supports single file or multiple files"""
    try:
        # Check for files (plural) or file (singular)
        files = request.files.getlist('files')
        if not files or all(f.filename == '' for f in files):
            # Try singular 'file'
            if 'file' in request.files and request.files['file'].filename:
                files = [request.files['file']]
            else:
                return jsonify({'error': 'No file uploaded'}), 400

        # Get parameters
        output_format = request.form.get('format', 'png').lower()
        quality = int(request.form.get('quality', 90))

        results = []
        for file in files:
            if file.filename == '' or not allowed_file(file.filename, ALLOWED_IMAGE_EXT):
                continue

            # Save input file
            input_path = save_uploaded_file(file)
            if not input_path:
                continue

            # Generate output path
            base_name = os.path.splitext(os.path.basename(input_path))[0]
            output_path = os.path.join(get_output_path(), f"{base_name}_converted.{output_format}")

            # Convert
            convert_image(input_path, output_path, quality)

            # Cleanup input
            os.remove(input_path)

            results.append({
                'original': file.filename,
                'output_file': os.path.basename(output_path),
                'download_url': url_for('download_file', filename=os.path.basename(output_path))
            })

        if not results:
            return jsonify({'error': 'No valid images to convert'}), 400

        # Return HTML snippet for HTMX
        html = '<div class="space-y-2">'
        for r in results:
            html += f'''
            <div class="bg-green-900/30 border border-green-700 rounded-lg p-3 flex items-center justify-between">
                <span class="text-green-400">{r['original']} → {r['output_file']}</span>
                <a href="{r['download_url']}" class="text-primary hover:text-indigo-400">Download</a>
            </div>'''
        html += '</div>'

        return html

    except Exception as e:
        logger.error(f"Convert image error: {e}")
        return f'<div class="bg-red-900/30 border border-red-700 rounded-lg p-3 text-red-400">Error: {str(e)}</div>', 500

# ============================================================================
# RESIZE OPERATIONS
# ============================================================================

@app.route('/resize/image', methods=['POST'])
def resize_image_route():
    """Resize image by percentage or dimensions"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400

        file = request.files['file']
        if not allowed_file(file.filename, ALLOWED_IMAGE_EXT):
            return jsonify({'error': 'Invalid file type'}), 400

        # Get parameters
        percent = int(request.form.get('percent', 50))

        # Save input file
        input_path = save_uploaded_file(file)
        if not input_path:
            return jsonify({'error': 'Failed to save file'}), 500

        # Generate output path
        ext = os.path.splitext(input_path)[1]
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        output_path = os.path.join(get_output_path(), f"{base_name}_resized{ext}")

        # Resize
        resize_image(input_path, output_path, percent)

        # Cleanup input
        os.remove(input_path)

        return jsonify({
            'success': True,
            'output_file': os.path.basename(output_path),
            'download_url': url_for('download_file', filename=os.path.basename(output_path))
        })

    except Exception as e:
        logger.error(f"Resize image error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/resize/video', methods=['POST'])
def resize_video_route():
    """Resize video to target resolution"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400

        file = request.files['file']
        if not allowed_file(file.filename, ALLOWED_VIDEO_EXT):
            return jsonify({'error': 'Invalid file type'}), 400

        # Get parameters
        target_height = int(request.form.get('height', 720))

        # Save input file
        input_path = save_uploaded_file(file)
        if not input_path:
            return jsonify({'error': 'Failed to save file'}), 500

        # Generate output path
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        output_path = os.path.join(get_output_path(), f"{base_name}_{target_height}p.mp4")

        # Resize
        resize_video(input_path, output_path, target_height)

        # Cleanup input
        os.remove(input_path)

        return jsonify({
            'success': True,
            'output_file': os.path.basename(output_path),
            'download_url': url_for('download_file', filename=os.path.basename(output_path))
        })

    except Exception as e:
        logger.error(f"Resize video error: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# CROP OPERATIONS
# ============================================================================

@app.route('/crop/image', methods=['POST'])
def crop_image_route():
    """Crop image with coordinates"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400

        file = request.files['file']
        if not allowed_file(file.filename, ALLOWED_IMAGE_EXT):
            return jsonify({'error': 'Invalid file type'}), 400

        # Get crop parameters
        x = int(request.form.get('x', 0))
        y = int(request.form.get('y', 0))
        w = int(request.form.get('width', 100))
        h = int(request.form.get('height', 100))

        # Save input file
        input_path = save_uploaded_file(file)
        if not input_path:
            return jsonify({'error': 'Failed to save file'}), 500

        # Generate output path
        ext = os.path.splitext(input_path)[1]
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        output_path = os.path.join(get_output_path(), f"{base_name}_cropped{ext}")

        # Crop
        crop_image(input_path, output_path, x, y, w, h)

        # Cleanup input
        os.remove(input_path)

        return jsonify({
            'success': True,
            'output_file': os.path.basename(output_path),
            'download_url': url_for('download_file', filename=os.path.basename(output_path))
        })

    except Exception as e:
        logger.error(f"Crop image error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/crop/video', methods=['POST'])
def crop_video_route():
    """Crop video with coordinates"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400

        file = request.files['file']
        if not allowed_file(file.filename, ALLOWED_VIDEO_EXT):
            return jsonify({'error': 'Invalid file type'}), 400

        # Get crop parameters
        x = int(request.form.get('x', 0))
        y = int(request.form.get('y', 0))
        w = int(request.form.get('width', 100))
        h = int(request.form.get('height', 100))

        # Save input file
        input_path = save_uploaded_file(file)
        if not input_path:
            return jsonify({'error': 'Failed to save file'}), 500

        # Generate output path
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        output_path = os.path.join(get_output_path(), f"{base_name}_cropped.mp4")

        # Crop
        crop_video(input_path, output_path, x, y, w, h)

        # Cleanup input
        os.remove(input_path)

        return jsonify({
            'success': True,
            'output_file': os.path.basename(output_path),
            'download_url': url_for('download_file', filename=os.path.basename(output_path))
        })

    except Exception as e:
        logger.error(f"Crop video error: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# COMPRESS OPERATIONS
# ============================================================================

@app.route('/compress/video', methods=['POST'])
def compress_video_route():
    """Compress video with preset"""
    try:
        if 'file' not in request.files:
            return '<div class="bg-red-900/30 border border-red-700 rounded-lg p-3 text-red-400">No file uploaded</div>', 400

        file = request.files['file']
        if not file.filename or not allowed_file(file.filename, ALLOWED_VIDEO_EXT):
            return '<div class="bg-red-900/30 border border-red-700 rounded-lg p-3 text-red-400">Invalid file type. Please upload a video file.</div>', 400

        # Get parameters
        preset = request.form.get('preset', 'balanced')  # balanced, compact, extreme

        # Save input file
        input_path = save_uploaded_file(file)
        if not input_path:
            return '<div class="bg-red-900/30 border border-red-700 rounded-lg p-3 text-red-400">Failed to save file</div>', 500

        # Generate output path
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        output_path = os.path.join(get_output_path(), f"{base_name}_compressed.mp4")

        # Compress
        compress_video(input_path, output_path, preset)

        # Get file sizes for comparison
        input_size = os.path.getsize(input_path)
        output_size = os.path.getsize(output_path)
        reduction = round((1 - output_size/input_size) * 100, 1)

        # Cleanup input
        os.remove(input_path)

        # Format sizes
        def format_size(bytes):
            if bytes >= 1024*1024*1024:
                return f"{bytes/1024/1024/1024:.1f} GB"
            elif bytes >= 1024*1024:
                return f"{bytes/1024/1024:.1f} MB"
            else:
                return f"{bytes/1024:.1f} KB"

        download_url = url_for('download_file', filename=os.path.basename(output_path))

        # Return HTML for HTMX
        return f'''
        <div class="bg-green-900/30 border border-green-700 rounded-lg p-4">
            <div class="flex items-center gap-2 text-green-400 mb-3">
                <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
                </svg>
                <span class="font-medium">Compression Complete!</span>
            </div>
            <div class="grid grid-cols-3 gap-4 text-sm mb-3">
                <div>
                    <span class="text-gray-400">Original</span>
                    <p class="text-white font-medium">{format_size(input_size)}</p>
                </div>
                <div>
                    <span class="text-gray-400">Compressed</span>
                    <p class="text-white font-medium">{format_size(output_size)}</p>
                </div>
                <div>
                    <span class="text-gray-400">Reduced</span>
                    <p class="text-green-400 font-medium">{reduction}%</p>
                </div>
            </div>
            <a href="{download_url}" class="inline-block px-4 py-2 bg-primary hover:bg-indigo-600 text-white rounded-lg transition-colors">
                Download Compressed Video
            </a>
        </div>'''

    except Exception as e:
        logger.error(f"Compress video error: {e}")
        return f'<div class="bg-red-900/30 border border-red-700 rounded-lg p-3 text-red-400">Error: {str(e)}</div>', 500

# ============================================================================
# TRIM OPERATIONS
# ============================================================================

@app.route('/trim')
def trim():
    """Trim operation page"""
    return render_template('trim.html')

@app.route('/trim/video', methods=['POST'])
def trim_video_route():
    """Trim video by start/end time"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400

        file = request.files['file']
        if not allowed_file(file.filename, ALLOWED_VIDEO_EXT):
            return jsonify({'error': 'Invalid file type'}), 400

        # Get parameters
        start_time = request.form.get('start', '00:00:00')
        end_time = request.form.get('end', '00:00:10')

        # Save input file
        input_path = save_uploaded_file(file)
        if not input_path:
            return jsonify({'error': 'Failed to save file'}), 500

        # Generate output path
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        output_path = os.path.join(get_output_path(), f"{base_name}_trimmed.mp4")

        # Trim
        trim_video(input_path, output_path, start_time, end_time)

        # Cleanup input
        os.remove(input_path)

        return jsonify({
            'success': True,
            'output_file': os.path.basename(output_path),
            'download_url': url_for('download_file', filename=os.path.basename(output_path))
        })

    except Exception as e:
        logger.error(f"Trim video error: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# JOIN OPERATIONS
# ============================================================================

@app.route('/join')
def join():
    """Join operation page"""
    return render_template('join.html')

@app.route('/join/videos', methods=['POST'])
def join_videos_route():
    """Join multiple videos into one"""
    try:
        files = request.files.getlist('files')
        if not files or len(files) < 2:
            return jsonify({'error': 'Please upload at least 2 videos'}), 400

        input_paths = []
        try:
            for file in files:
                if file.filename and allowed_file(file.filename, ALLOWED_VIDEO_EXT):
                    path = save_uploaded_file(file)
                    if path:
                        input_paths.append(path)

            if len(input_paths) < 2:
                return jsonify({'error': 'Need at least 2 valid video files'}), 400

            # Generate output path
            output_path = os.path.join(get_output_path(), f"joined_{uuid.uuid4().hex[:8]}.mp4")

            # Join
            join_videos(input_paths, output_path)

            return jsonify({
                'success': True,
                'output_file': os.path.basename(output_path),
                'download_url': url_for('download_file', filename=os.path.basename(output_path))
            })

        finally:
            # Cleanup input files
            for path in input_paths:
                if os.path.exists(path):
                    os.remove(path)

    except Exception as e:
        logger.error(f"Join videos error: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# VIDEO CONVERT OPERATIONS
# ============================================================================

VIDEO_FORMATS = {
    'mp4': {'name': 'MP4', 'desc': 'Most compatible format'},
    'webm': {'name': 'WebM', 'desc': 'Web-optimized format'},
    'mkv': {'name': 'MKV', 'desc': 'Container for any codec'},
    'avi': {'name': 'AVI', 'desc': 'Legacy format'},
    'mov': {'name': 'MOV', 'desc': 'Apple format'}
}

@app.route('/convert/video', methods=['POST'])
def convert_video_route():
    """Convert video to different format"""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file uploaded'}), 400

        file = request.files['file']
        if not allowed_file(file.filename, ALLOWED_VIDEO_EXT):
            return jsonify({'error': 'Invalid file type'}), 400

        # Get parameters
        output_format = request.form.get('format', 'mp4').lower()

        # Save input file
        input_path = save_uploaded_file(file)
        if not input_path:
            return jsonify({'error': 'Failed to save file'}), 500

        # Generate output path
        base_name = os.path.splitext(os.path.basename(input_path))[0]
        output_path = os.path.join(get_output_path(), f"{base_name}_converted.{output_format}")

        # Convert
        convert_video(input_path, output_path, output_format)

        # Cleanup input
        os.remove(input_path)

        return jsonify({
            'success': True,
            'output_file': os.path.basename(output_path),
            'download_url': url_for('download_file', filename=os.path.basename(output_path))
        })

    except Exception as e:
        logger.error(f"Convert video error: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================================================
# DOCUMENT CONVERT OPERATIONS
# ============================================================================

@app.route('/convert/document', methods=['POST'])
def convert_document_route():
    """Convert documents (MD, DOCX, etc.)"""
    try:
        files = request.files.getlist('files')
        if not files or all(f.filename == '' for f in files):
            return '<div class="bg-red-900/30 border border-red-700 rounded-lg p-3 text-red-400">No files uploaded</div>', 400

        target_format = request.form.get('target_format', 'pdf').lower()

        results = []
        for file in files:
            if file.filename == '' or not allowed_file(file.filename, ALLOWED_DOC_EXT):
                continue

            # Save input file
            input_path = save_uploaded_file(file)
            if not input_path:
                continue

            # Generate output path
            base_name = os.path.splitext(os.path.basename(input_path))[0]
            output_path = os.path.join(get_output_path(), f"{base_name}_converted.{target_format}")

            try:
                convert_document(input_path, output_path, target_format)
                results.append({
                    'original': file.filename,
                    'output_file': os.path.basename(output_path),
                    'download_url': url_for('download_file', filename=os.path.basename(output_path))
                })
            except Exception as e:
                logger.error(f"Document conversion error for {file.filename}: {e}")
            finally:
                # Cleanup input
                if os.path.exists(input_path):
                    os.remove(input_path)

        if not results:
            return '<div class="bg-red-900/30 border border-red-700 rounded-lg p-3 text-red-400">No valid documents to convert</div>', 400

        # Return HTML for HTMX
        html = '<div class="space-y-2">'
        for r in results:
            html += f'''
            <div class="bg-green-900/30 border border-green-700 rounded-lg p-3 flex items-center justify-between">
                <span class="text-green-400">{r['original']} → {r['output_file']}</span>
                <a href="{r['download_url']}" class="text-primary hover:text-indigo-400">Download</a>
            </div>'''
        html += '</div>'

        return html

    except Exception as e:
        logger.error(f"Convert document error: {e}")
        return f'<div class="bg-red-900/30 border border-red-700 rounded-lg p-3 text-red-400">Error: {str(e)}</div>', 500

@app.route('/convert/pdf-to-png', methods=['POST'])
def convert_pdf_to_png_route():
    """Convert PDF pages to PNG images"""
    try:
        files = request.files.getlist('files')
        if not files or all(f.filename == '' for f in files):
            return '<div class="bg-red-900/30 border border-red-700 rounded-lg p-3 text-red-400">No files uploaded</div>', 400

        dpi = int(request.form.get('dpi', 300))

        results = []
        for file in files:
            if file.filename == '' or not file.filename.lower().endswith('.pdf'):
                continue

            # Save input file
            input_path = save_uploaded_file(file)
            if not input_path:
                continue

            try:
                # Use pdftoppm for PDF to PNG conversion
                base_name = os.path.splitext(os.path.basename(input_path))[0]
                output_prefix = os.path.join(get_output_path(), f"{base_name}_page")

                cmd = ['pdftoppm', '-png', '-r', str(dpi), input_path, output_prefix]
                subprocess.run(cmd, check=True)

                # Find all generated PNG files
                png_files = glob.glob(f"{output_prefix}*.png")
                png_files.sort()

                for png_file in png_files:
                    results.append({
                        'original': file.filename,
                        'output_file': os.path.basename(png_file),
                        'download_url': url_for('download_file', filename=os.path.basename(png_file))
                    })

            except Exception as e:
                logger.error(f"PDF to PNG error for {file.filename}: {e}")
            finally:
                # Cleanup input
                if os.path.exists(input_path):
                    os.remove(input_path)

        if not results:
            return '<div class="bg-red-900/30 border border-red-700 rounded-lg p-3 text-red-400">No valid PDFs to convert</div>', 400

        # Return HTML for HTMX
        html = '<div class="space-y-2">'
        for r in results:
            html += f'''
            <div class="bg-green-900/30 border border-green-700 rounded-lg p-3 flex items-center justify-between">
                <span class="text-green-400">{r['original']} → {r['output_file']}</span>
                <a href="{r['download_url']}" class="text-primary hover:text-indigo-400">Download</a>
            </div>'''
        html += '</div>'

        return html

    except Exception as e:
        logger.error(f"PDF to PNG error: {e}")
        return f'<div class="bg-red-900/30 border border-red-700 rounded-lg p-3 text-red-400">Error: {str(e)}</div>', 500

# ============================================================================
# DOWNLOAD OPERATIONS
# ============================================================================

@app.route('/download/info', methods=['POST'])
def download_info_route():
    """Get video info before downloading"""
    try:
        url = request.form.get('url')
        if not url:
            return '<div class="bg-red-900/30 border border-red-700 rounded-lg p-3 text-red-400">No URL provided</div>', 400

        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)

            title = info.get('title', 'Unknown')
            duration = info.get('duration', 0)
            thumbnail = info.get('thumbnail', '')
            uploader = info.get('uploader', 'Unknown')

            # Format duration
            if duration:
                mins, secs = divmod(int(duration), 60)
                hours, mins = divmod(mins, 60)
                if hours:
                    duration_str = f"{hours}:{mins:02d}:{secs:02d}"
                else:
                    duration_str = f"{mins}:{secs:02d}"
            else:
                duration_str = "Unknown"

            return f'''
            <div class="bg-gray-900 rounded-lg p-4" data-video-url="{url}">
                <div class="flex gap-4">
                    <img src="{thumbnail}" alt="Thumbnail" class="w-40 h-24 object-cover rounded-lg">
                    <div class="flex-1">
                        <h3 class="text-white font-semibold text-lg">{title}</h3>
                        <p class="text-gray-400 text-sm mt-1">{uploader}</p>
                        <p class="text-gray-500 text-sm mt-1">Duration: {duration_str}</p>
                    </div>
                </div>
            </div>
            '''

    except Exception as e:
        logger.error(f"Download info error: {e}")
        return f'<div class="bg-red-900/30 border border-red-700 rounded-lg p-3 text-red-400">Error: {str(e)}</div>', 500

@app.route('/download/start', methods=['POST'])
def download_start_route():
    """Start video download with progress feedback"""
    try:
        url = request.form.get('url')
        quality = request.form.get('quality', 'best')

        if not url:
            return '<div class="bg-red-900/30 border border-red-700 rounded-lg p-3 text-red-400">No URL provided</div>', 400

        # Build format string based on quality
        if quality == 'audio':
            format_str = 'bestaudio[ext=m4a]/bestaudio/best'
        elif quality == 'best':
            format_str = 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best'
        else:
            # e.g., 1080p, 720p, 480p
            height = quality.replace('p', '')
            format_str = f'bestvideo[height<={height}][ext=mp4]+bestaudio[ext=m4a]/best[height<={height}][ext=mp4]/best'

        save_path = os.path.join(os.path.expanduser(config.get('storage.paths.base')), 'files/output')
        os.makedirs(save_path, exist_ok=True)

        ydl_opts = {
            'outtmpl': f'{save_path}/%(title)s_%(id)s.%(ext)s',
            'format': format_str,
            'quiet': True,
            'restrictfilenames': True,
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            filename = ydl.prepare_filename(info)

            if os.path.exists(filename):
                download_url = url_for('download_file', filename=os.path.basename(filename))
                return f'''
                <div class="bg-green-900/30 border border-green-700 rounded-lg p-4">
                    <div class="flex items-center gap-2 text-green-400 mb-3">
                        <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
                        </svg>
                        <span class="font-medium">Download Complete!</span>
                    </div>
                    <p class="text-gray-300 mb-3">{info.get('title', 'Video')}</p>
                    <a href="{download_url}" class="inline-block px-4 py-2 bg-primary hover:bg-indigo-600 text-white rounded-lg transition-colors">
                        Download File
                    </a>
                </div>
                '''
            else:
                return '<div class="bg-red-900/30 border border-red-700 rounded-lg p-3 text-red-400">Download failed - file not found</div>', 500

    except Exception as e:
        logger.error(f"Download start error: {e}")
        return f'<div class="bg-red-900/30 border border-red-700 rounded-lg p-3 text-red-400">Error: {str(e)}</div>', 500

@app.route('/download/video', methods=['POST'])
def download_video_route():
    """Download video from URL (YouTube, etc.)"""
    try:
        url = request.form.get('url')
        if not url:
            return jsonify({'error': 'No URL provided'}), 400

        # Optional auth
        username = request.form.get('username')
        password = request.form.get('password')

        # Download
        output_path = download_youtube(url, username, password)

        if output_path and os.path.exists(output_path):
            return jsonify({
                'success': True,
                'output_file': os.path.basename(output_path),
                'download_url': url_for('download_file', filename=os.path.basename(output_path))
            })
        else:
            return jsonify({'error': 'Download failed'}), 500

    except Exception as e:
        import traceback
        logger.error(f"Download video error: {e}")
        logger.error(traceback.format_exc())
        return jsonify({'error': str(e)}), 500

# ============================================================================
# FILE SERVING
# ============================================================================

@app.route('/files/download/<filename>')
def download_file(filename):
    """Serve a file for download"""
    filename = secure_filename(filename)
    filepath = os.path.join(get_output_path(), filename)

    if os.path.exists(filepath):
        return send_file(filepath, as_attachment=True)

    # Also check staging
    filepath = os.path.join(get_upload_path(), filename)
    if os.path.exists(filepath):
        return send_file(filepath, as_attachment=True)

    return jsonify({'error': 'File not found'}), 404

# ============================================================================
# API ENDPOINTS
# ============================================================================

@app.route('/api/dashboard/stats')
def api_dashboard_stats():
    """Get dashboard statistics"""
    return jsonify(get_dashboard_stats())

@app.route('/api/files')
def api_list_files():
    """List all files"""
    try:
        output_files = []
        output_dir = get_output_path()
        for f in os.listdir(output_dir):
            filepath = os.path.join(output_dir, f)
            if os.path.isfile(filepath):
                output_files.append({
                    'name': f,
                    'size': os.path.getsize(filepath),
                    'download_url': url_for('download_file', filename=f)
                })
        return jsonify({'files': output_files})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/tasks')
def api_list_tasks():
    """List all tasks"""
    try:
        conn = get_db_connection('tasks')
        tasks = conn.execute('SELECT * FROM tasks ORDER BY created_at DESC LIMIT 50').fetchall()
        conn.close()
        return jsonify({'tasks': [dict(t) for t in tasks]})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'geniehelper-media-hub',
        'version': config.get('app.version', '1.0.0')
    })

# ============================================================================
# WORKFLOW PIPELINE API
# ============================================================================

# Sites that commonly require authentication
SITES_REQUIRING_AUTH = {
    'instagram': {'name': 'Instagram', 'supports_cookies': True, 'supports_login': True},
    'facebook': {'name': 'Facebook', 'supports_cookies': True, 'supports_login': True},
    'tiktok': {'name': 'TikTok', 'supports_cookies': True, 'supports_login': False},
    'twitter': {'name': 'Twitter/X', 'supports_cookies': True, 'supports_login': True},
    'vimeo': {'name': 'Vimeo', 'supports_cookies': True, 'supports_login': True},
    'dailymotion': {'name': 'Dailymotion', 'supports_cookies': True, 'supports_login': True},
    'twitch': {'name': 'Twitch', 'supports_cookies': True, 'supports_login': False},
    'reddit': {'name': 'Reddit', 'supports_cookies': True, 'supports_login': False},
    'patreon': {'name': 'Patreon', 'supports_cookies': True, 'supports_login': True},
    'onlyfans': {'name': 'OnlyFans', 'supports_cookies': True, 'supports_login': False},
}

def detect_extractor(url):
    """Detect which yt-dlp extractor will be used for a URL"""
    try:
        with yt_dlp.YoutubeDL({'quiet': True}) as ydl:
            # Get list of extractors that match this URL
            for ie in ydl._ies:
                if ie.suitable(url):
                    return ie.IE_NAME.lower().split(':')[0]
    except:
        pass

    # Fallback: check URL patterns
    url_lower = url.lower()
    if 'instagram.com' in url_lower or 'instagr.am' in url_lower:
        return 'instagram'
    elif 'facebook.com' in url_lower or 'fb.watch' in url_lower:
        return 'facebook'
    elif 'tiktok.com' in url_lower:
        return 'tiktok'
    elif 'twitter.com' in url_lower or 'x.com' in url_lower:
        return 'twitter'
    elif 'vimeo.com' in url_lower:
        return 'vimeo'
    elif 'twitch.tv' in url_lower:
        return 'twitch'
    elif 'reddit.com' in url_lower:
        return 'reddit'
    elif 'youtube.com' in url_lower or 'youtu.be' in url_lower:
        return 'youtube'
    return 'generic'

@app.route('/api/video/info', methods=['POST'])
def api_video_info():
    """Get video info from URL, with optional credentials"""
    try:
        url = request.form.get('url')
        if not url:
            return jsonify({'success': False, 'error': 'No URL provided'}), 400

        # Get optional credentials
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        cookies_text = request.form.get('cookies', '')

        # Detect the site/extractor
        extractor = detect_extractor(url)
        site_info = SITES_REQUIRING_AUTH.get(extractor, {})
        site_name = site_info.get('name', extractor.title())

        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'extract_flat': False,
            'socket_timeout': 30,
        }

        # Add credentials if provided
        if username and password:
            ydl_opts['username'] = username
            ydl_opts['password'] = password

        # Handle cookies if provided
        cookie_file = None
        if cookies_text:
            import tempfile
            # Save cookies to temp file in Netscape format
            cookie_file = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False)
            cookie_file.write(cookies_text)
            cookie_file.close()
            ydl_opts['cookiefile'] = cookie_file.name

        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=False)

                title = info.get('title', 'Unknown')
                duration = info.get('duration', 0)
                thumbnail = info.get('thumbnail', '')
                uploader = info.get('uploader', 'Unknown')
                extractor_key = info.get('extractor_key', extractor).lower()

                # Get available formats
                formats = info.get('formats', [])
                format_options = []
                seen = set()
                for f in formats:
                    height = f.get('height')
                    ext = f.get('ext', 'mp4')
                    if height and height not in seen:
                        seen.add(height)
                        format_options.append({
                            'height': height,
                            'ext': ext,
                            'format_id': f.get('format_id'),
                            'filesize': f.get('filesize') or f.get('filesize_approx')
                        })
                format_options.sort(key=lambda x: x['height'], reverse=True)

                # Format duration
                if duration:
                    mins, secs = divmod(int(duration), 60)
                    hours, mins = divmod(mins, 60)
                    if hours:
                        duration_str = f"{hours}:{mins:02d}:{secs:02d}"
                    else:
                        duration_str = f"{mins}:{secs:02d}"
                else:
                    duration_str = "Unknown"

                return jsonify({
                    'success': True,
                    'title': title,
                    'duration': duration_str,
                    'duration_seconds': duration,
                    'thumbnail': thumbnail,
                    'uploader': uploader,
                    'extractor': extractor_key,
                    'site_name': site_name,
                    'formats': format_options[:6],  # Top 6 quality options
                    'requires_auth': extractor in SITES_REQUIRING_AUTH,
                    'auth_info': site_info
                })
        finally:
            # Cleanup cookie file
            if cookie_file:
                try:
                    os.remove(cookie_file.name)
                except:
                    pass

    except yt_dlp.utils.DownloadError as e:
        error_msg = str(e)
        extractor = detect_extractor(url)
        site_info = SITES_REQUIRING_AUTH.get(extractor, {})

        # Check if this is an auth error
        needs_auth = any(x in error_msg.lower() for x in ['login', 'sign in', 'private', 'authentication', 'cookie', 'session'])

        if needs_auth and extractor in SITES_REQUIRING_AUTH:
            return jsonify({
                'success': False,
                'needs_auth': True,
                'extractor': extractor,
                'site_name': site_info.get('name', extractor.title()),
                'supports_login': site_info.get('supports_login', False),
                'supports_cookies': site_info.get('supports_cookies', True),
                'error': f'This {site_info.get("name", "site")} content requires authentication. Please provide credentials or cookies.'
            })

        return jsonify({'success': False, 'error': error_msg}), 400
    except Exception as e:
        logger.error(f"Video info error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/pipeline/start', methods=['POST'])
def api_pipeline_start():
    """Start a media processing pipeline"""
    try:
        source_type = request.form.get('source_type')
        actions = json.loads(request.form.get('actions', '[]'))
        configs = json.loads(request.form.get('configs', '{}'))

        # Capture request data before thread starts
        download_url = request.form.get('url', '')
        uploaded_file_path = None

        # Capture credentials for download
        download_username = request.form.get('username', '')
        download_password = request.form.get('password', '')
        download_cookies = request.form.get('cookies', '')
        download_format_id = request.form.get('format_id', '')

        # Handle file upload immediately (before thread)
        if source_type == 'upload' and 'file' in request.files:
            file = request.files['file']
            if file and file.filename:
                uploaded_file_path = save_uploaded_file(file)

        if not actions:
            return jsonify({'success': False, 'error': 'No actions specified'}), 400

        # Generate task ID
        task_id = uuid.uuid4().hex[:12]

        # Initialize task tracking
        with pipeline_lock:
            pipeline_tasks[task_id] = {
                'status': 'starting',
                'current_step': 0,
                'total_steps': len(actions),
                'progress': 0,
                'message': 'Initializing...',
                'actions': actions,
                'configs': configs,
                'result_file': None,
                'error': None
            }

        # Start processing in background thread
        def run_pipeline(src_type, url, file_path, task_actions, task_configs, username='', password='', cookies='', format_id=''):
            try:
                input_path = None
                cookie_file = None

                # Step 1: Get source file
                with pipeline_lock:
                    pipeline_tasks[task_id]['message'] = 'Getting source file...'
                    pipeline_tasks[task_id]['progress'] = 5

                if src_type == 'download':
                    # Download the video
                    save_path = get_output_path()
                    ydl_opts = {
                        'outtmpl': f'{save_path}/%(title)s_%(id)s.%(ext)s',
                        'format': format_id if format_id else 'best[ext=mp4]/best',
                        'quiet': True,
                        'restrictfilenames': True,
                        'ffmpeg_location': '/usr/bin/ffmpeg',
                        'postprocessors': [{
                            'key': 'FFmpegVideoConvertor',
                            'preferedformat': 'mp4',
                        }],
                    }

                    # Add credentials if provided
                    if username and password:
                        ydl_opts['username'] = username
                        ydl_opts['password'] = password

                    # Handle cookies
                    if cookies:
                        import tempfile
                        cookie_file = tempfile.NamedTemporaryFile(mode='w', suffix='.txt', delete=False)
                        cookie_file.write(cookies)
                        cookie_file.close()
                        ydl_opts['cookiefile'] = cookie_file.name

                    try:
                        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                            info = ydl.extract_info(url, download=True)
                            input_path = ydl.prepare_filename(info)
                            # Handle potential format conversion in filename
                            if not os.path.exists(input_path):
                                base = os.path.splitext(input_path)[0]
                                if os.path.exists(base + '.mp4'):
                                    input_path = base + '.mp4'
                    finally:
                        # Cleanup cookie file
                        if cookie_file:
                            try:
                                os.remove(cookie_file.name)
                            except:
                                pass
                else:
                    # Use the already-saved uploaded file
                    input_path = file_path

                if not input_path or not os.path.exists(input_path):
                    raise Exception('Failed to get source file')

                current_file = input_path
                step_progress = 90 // len(task_actions)

                # Process each action
                for i, action_id in enumerate(task_actions):
                    with pipeline_lock:
                        pipeline_tasks[task_id]['current_step'] = i
                        pipeline_tasks[task_id]['message'] = f'Processing: {action_id.title()}...'
                        pipeline_tasks[task_id]['progress'] = 10 + (i * step_progress)

                    config = task_configs.get(action_id, {})
                    base_name = os.path.splitext(os.path.basename(current_file))[0]
                    output_dir = get_output_path()

                    if action_id == 'compress':
                        preset = config.get('preset', 'balanced')
                        output_path = os.path.join(output_dir, f"{base_name}_compressed.mp4")
                        compress_video(current_file, output_path, preset)
                        if current_file != input_path:
                            os.remove(current_file)
                        current_file = output_path

                    elif action_id == 'resize':
                        height = int(config.get('height', 1080))
                        output_path = os.path.join(output_dir, f"{base_name}_{height}p.mp4")
                        resize_video(current_file, output_path, height)
                        if current_file != input_path:
                            os.remove(current_file)
                        current_file = output_path

                    elif action_id == 'trim':
                        start = config.get('start', '00:00:00')
                        end = config.get('end', '00:01:00')
                        output_path = os.path.join(output_dir, f"{base_name}_trimmed.mp4")
                        trim_video(current_file, output_path, start, end)
                        if current_file != input_path:
                            os.remove(current_file)
                        current_file = output_path

                    elif action_id == 'crop':
                        output_path = os.path.join(output_dir, f"{base_name}_cropped.mp4")

                        # Check if custom coordinates are provided
                        use_custom = config.get('useCustom', False)
                        if use_custom and config.get('width') and config.get('height'):
                            # Use custom coordinates from interactive crop
                            x = int(config.get('x', 0))
                            y = int(config.get('y', 0))
                            new_w = int(config.get('width', 1920))
                            new_h = int(config.get('height', 1080))
                            crop_video(current_file, output_path, x, y, new_w, new_h)
                        else:
                            # Calculate crop dimensions based on ratio preset
                            ratio = config.get('ratio', '16:9')
                            info = get_media_info(current_file)
                            w, h = info.get('width', 1920), info.get('height', 1080)

                            ratio_map = {
                                '16:9': (16, 9), '9:16': (9, 16), '1:1': (1, 1),
                                '4:3': (4, 3), '4:5': (4, 5)
                            }
                            if ratio in ratio_map:
                                rw, rh = ratio_map[ratio]
                                if w/h > rw/rh:
                                    new_w = int(h * rw / rh)
                                    new_h = h
                                    x = (w - new_w) // 2
                                    y = 0
                                else:
                                    new_w = w
                                    new_h = int(w * rh / rw)
                                    x = 0
                                    y = (h - new_h) // 2
                                crop_video(current_file, output_path, x, y, new_w, new_h)
                            else:
                                # Custom ratio not recognized - just copy
                                import shutil
                                shutil.copy(current_file, output_path)

                        if current_file != input_path:
                            os.remove(current_file)
                        current_file = output_path

                    elif action_id == 'convert':
                        fmt = config.get('format', 'mp4')
                        output_path = os.path.join(output_dir, f"{base_name}_converted.{fmt}")
                        convert_video(current_file, output_path, fmt)
                        if current_file != input_path:
                            os.remove(current_file)
                        current_file = output_path

                    elif action_id == 'split':
                        # Split into parts - for now, just pass through
                        parts = int(config.get('parts', 3))
                        output_path = current_file  # Split would create multiple files

                # Cleanup original if different from current
                if src_type == 'upload' and input_path != current_file and os.path.exists(input_path):
                    os.remove(input_path)

                # Complete
                with pipeline_lock:
                    pipeline_tasks[task_id]['status'] = 'complete'
                    pipeline_tasks[task_id]['progress'] = 100
                    pipeline_tasks[task_id]['message'] = 'Complete!'
                    pipeline_tasks[task_id]['current_step'] = len(task_actions)
                    pipeline_tasks[task_id]['result_file'] = os.path.basename(current_file)

            except Exception as e:
                logger.error(f"Pipeline error: {e}")
                import traceback
                traceback.print_exc()
                with pipeline_lock:
                    pipeline_tasks[task_id]['status'] = 'error'
                    pipeline_tasks[task_id]['error'] = str(e)
                    pipeline_tasks[task_id]['message'] = f'Error: {str(e)}'

        # Start the pipeline thread with captured data
        thread = threading.Thread(
            target=run_pipeline,
            args=(source_type, download_url, uploaded_file_path, actions, configs,
                  download_username, download_password, download_cookies, download_format_id)
        )
        thread.daemon = True
        thread.start()

        return jsonify({'success': True, 'task_id': task_id})

    except Exception as e:
        logger.error(f"Pipeline start error: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/pipeline/status/<task_id>')
def api_pipeline_status(task_id):
    """Get pipeline status"""
    with pipeline_lock:
        if task_id not in pipeline_tasks:
            return jsonify({'error': 'Task not found'}), 404

        task = pipeline_tasks[task_id]
        return jsonify({
            'status': task['status'],
            'current_step': task['current_step'],
            'total_steps': task['total_steps'],
            'progress': task['progress'],
            'message': task['message'],
            'result_file': task['result_file'],
            'error': task['error']
        })

@app.route('/api/queue/count')
def api_queue_count():
    """Get count of active pipeline tasks"""
    with pipeline_lock:
        active = sum(1 for t in pipeline_tasks.values() if t['status'] not in ['complete', 'error'])
        return jsonify({'count': active})

# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(e):
    if request.path.startswith('/api/'):
        return jsonify({'error': 'Not found'}), 404
    return render_template('index.html', error='Page not found'), 404

@app.errorhandler(413)
def file_too_large(e):
    max_mb = config.get('storage.max_upload_mb', 500)
    return jsonify({'error': f'File too large. Maximum size is {max_mb}MB'}), 413

@app.errorhandler(500)
def server_error(e):
    logger.error(f"Server error: {e}")
    if request.path.startswith('/api/'):
        return jsonify({'error': 'Internal server error'}), 500
    return render_template('index.html', error='Server error'), 500

# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    host = config.get('app.host', '0.0.0.0')
    port = int(config.get('app.port', 5000))
    debug = config.get('app.debug', False)

    logger.info(f"Starting GenieHelper Media Hub on {host}:{port}")
    app.run(host=host, port=port, debug=debug)
