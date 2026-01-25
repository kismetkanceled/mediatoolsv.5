# GenieHelper Media Hub

A Flask-based web application for media processing operations including image conversion, video compression, cropping, resizing, and YouTube downloads. Features an interactive dashboard UI with drill-down navigation and a Chrome browser extension.

**Live URL:** [https://impactgenie.me](https://impactgenie.me)

## Features

### Media Operations
- **Image Conversion** - Convert between JPG, PNG, WebP, GIF, BMP formats
- **Image Resize** - Scale images by percentage
- **Image Crop** - Interactive cropping with visual editor
- **Video Compression** - Balanced, Compact, and Extreme presets (CRF 23/28/32)
- **Video Resize** - Scale to target resolutions (720p, 1080p, etc.)
- **Video Crop** - Frame selection and cropping
- **Video Trim** - Cut segments from videos
- **Video Join** - Merge multiple video files
- **YouTube Download** - Download videos via yt-dlp
- **Document Conversion** - PDF, DOCX, Markdown, HTML support

### User Interface
- Interactive logo-driven hub with drill-down navigation
- Dark theme with glassmorphism design
- HTMX-powered dynamic updates
- Mobile-responsive (2-col → 5-col grid)
- Real-time task queue monitoring

### Browser Extension
- Chrome extension for quick access
- Context menu integration
- Direct media uploads from browser

## Tech Stack

| Layer | Technology |
|-------|------------|
| Backend | Flask 3.1, Python 3.12 |
| Frontend | Jinja2, Tailwind CSS, HTMX |
| Media Processing | FFmpeg, ImageMagick, Pillow |
| Video Downloads | yt-dlp |
| Database | SQLite (files.db, tasks.db) |
| Server | IONOS/Plesk, AlmaLinux |

## Project Structure

```
httpdocs/
├── app.py                      # Main Flask application (routes, API)
├── config/
│   ├── config_loader.py        # YAML configuration loader
│   └── default.yaml            # Default settings
├── services/
│   ├── database.py             # SQLite database operations
│   ├── file_manager.py         # File upload/download management
│   ├── media/
│   │   ├── image_ops.py        # Image processing (Pillow/ImageMagick)
│   │   ├── video_ops.py        # Video processing (FFmpeg)
│   │   ├── doc_ops.py          # Document conversion
│   │   └── media_info.py       # Media metadata extraction
│   └── task_queue/
│       └── threading_backend.py # Background task processing
├── templates/
│   ├── workflow.html           # Main workflow page
│   ├── new/
│   │   └── dashboard_interactive.html  # Interactive hub UI
│   ├── convert.html            # Image conversion
│   ├── resize.html             # Resize operations
│   ├── crop.html               # Cropping interface
│   ├── compress.html           # Video compression
│   ├── download.html           # YouTube downloader
│   ├── queue.html              # Task queue view
│   └── base.html               # Base template
├── static/
│   ├── css/                    # Stylesheets
│   ├── js/                     # JavaScript
│   └── img/                    # Images and logo
├── extension-ui/               # Chrome extension
│   ├── manifest.json
│   ├── background.js
│   └── contentScript.js
├── files/
│   ├── staging/                # Uploaded files (temporary)
│   └── output/                 # Processed output files
├── data/                       # Application data
├── logs/                       # Application logs
└── media-output/               # Public output directory
```

## API Endpoints

### Pages
| Route | Description |
|-------|-------------|
| `GET /` | Main workflow page |
| `GET /dashboard` | Interactive hub dashboard |
| `GET /convert` | Image conversion page |
| `GET /resize` | Resize operations page |
| `GET /crop` | Cropping interface |
| `GET /compress` | Video compression page |
| `GET /download` | YouTube downloader |
| `GET /files` | File browser |
| `GET /queue` | Task queue view |

### Operations API
| Route | Method | Description |
|-------|--------|-------------|
| `/convert/image` | POST | Convert image format |
| `/resize/image` | POST | Resize image by percent |
| `/resize/video` | POST | Resize video resolution |
| `/crop/image` | POST | Crop image |
| `/crop/video` | POST | Crop video |
| `/compress/video` | POST | Compress video |
| `/download/video` | POST | Download YouTube video |
| `/trim/video` | POST | Trim video segment |
| `/join/videos` | POST | Join multiple videos |

### Data API
| Route | Method | Description |
|-------|--------|-------------|
| `/api/files` | GET | List all files |
| `/api/files/<id>` | GET/DELETE | File operations |
| `/api/tasks` | GET | List tasks |
| `/api/dashboard/stats` | GET | Dashboard statistics |

## Installation

### Prerequisites
- Python 3.12+
- FFmpeg (with libx264, libvpx)
- ImageMagick
- yt-dlp

### Setup

```bash
# Clone repository
git clone https://github.com/yourusername/geniehelper-media-hub.git
cd geniehelper-media-hub

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Create directories
mkdir -p files/staging files/output logs data

# Run development server
export FLASK_ENV=development
python app.py
```

### Docker Deployment

```bash
docker-compose up -d
```

## Configuration

Edit `config/default.yaml`:

```yaml
app:
  secret_key: "your-secret-key"
  debug: false

storage:
  max_upload_mb: 500
  paths:
    base: "."

logging:
  level: INFO
  format: "%(asctime)s - %(levelname)s - %(message)s"
```

## Usage

1. **Access the Dashboard** - Navigate to `/dashboard` for the interactive hub
2. **Select Operation** - Click on Convert, Resize, Crop, Compress, or Download
3. **Upload Media** - Drag and drop or click to select files
4. **Configure Options** - Set format, quality, dimensions as needed
5. **Process** - Click the action button to start processing
6. **Download** - Retrieve processed files from the output

## Browser Extension

1. Open Chrome → Extensions → Developer Mode
2. Click "Load unpacked"
3. Select the `extension-ui/` directory
4. Use the extension popup for quick access

## Development

### Adding New Operations

1. Add processing function in `services/media/`
2. Create route in `app.py`
3. Add template in `templates/`
4. Wire navigation in dashboard

### Running Tests

```bash
pytest tests/
```

## License

MIT License - See LICENSE file

## Attribution

Built by Anthropic & EthosX

---

**Version:** 1.0.0
**Last Updated:** January 25, 2026
