import os
import uuid
import re
import shutil
import glob
from services.database import get_db_connection
from config.config_loader import config

class FileManager:
    def __init__(self):
        self.base_path = os.path.expanduser(config.get('storage.paths.base'))
        
        # Data Directories
        self.import_dir = os.path.join(self.base_path, 'files/imported')
        self.staging_dir = os.path.join(self.base_path, 'files/staging')
        self.output_dir = os.path.join(self.base_path, 'files/output')
        
        # System Directories
        self.logs_dir = os.path.join(self.base_path, 'logs')
        self.temp_dir = os.path.join(self.base_path, 'temp')
        
        # Ensure all dirs exist
        for d in [self.import_dir, self.staging_dir, self.output_dir, self.logs_dir, self.temp_dir]:
            os.makedirs(d, exist_ok=True)
            
    def sanitize_filename(self, filename):
        filename = filename.replace(' ', '_')
        filename = re.sub(r'[^\w\.-]', '', filename)
        return filename

    def save_upload(self, file_obj):
        file_uuid = str(uuid.uuid4())
        original_clean = self.sanitize_filename(file_obj.filename)
        name_part, ext_part = os.path.splitext(original_clean)
        
        # Append _temp suffix
        storage_filename = f"{name_part}_temp{ext_part}"
        save_path = os.path.join(self.import_dir, storage_filename)
        
        if os.path.exists(save_path):
             storage_filename = f"{name_part}_{file_uuid[:8]}_temp{ext_part}"
             save_path = os.path.join(self.import_dir, storage_filename)
             
        file_obj.save(save_path)
        size = os.path.getsize(save_path)
        
        # Save to DB
        conn = get_db_connection()
        conn.execute(
            'INSERT INTO files (uuid, original_filename, file_type, size_bytes, storage_path, status) VALUES (?, ?, ?, ?, ?, ?)',
            (file_uuid, original_clean, ext_part, size, save_path, 'staged')
        )
        conn.commit()
        conn.close()
        
        return file_uuid

    def delete_file(self, file_uuid):
        conn = get_db_connection()
        file_data = conn.execute('SELECT storage_path FROM files WHERE uuid = ?', (file_uuid,)).fetchone()
        
        if file_data and os.path.exists(file_data['storage_path']):
            try:
                os.remove(file_data['storage_path'])
            except OSError:
                pass 
        
        conn.execute('DELETE FROM files WHERE uuid = ?', (file_uuid,))
        conn.commit()
        conn.close()

    def purge_temp_files(self):
        """
        Deep Clean:
        1. Deletes Source Files (Imported/Staging)
        2. Deletes System Logs and Temp data
        3. Clears DB History (Files AND Tasks)
        4. Removes temporary config files
        """
        count = 0
        
        # 1. Clear Database (Files and Task History)
        conn = get_db_connection()
        conn.execute('DELETE FROM files')
        conn.execute('DELETE FROM tasks')
        conn.commit()
        conn.close()

        # 2. Directories to Clean (Keep Output folder safe!)
        dirs_to_clean = [self.import_dir, self.staging_dir, self.logs_dir, self.temp_dir]
        
        for target_dir in dirs_to_clean:
            if os.path.exists(target_dir):
                for filename in os.listdir(target_dir):
                    file_path = os.path.join(target_dir, filename)
                    try:
                        if os.path.isfile(file_path) or os.path.islink(file_path):
                            os.unlink(file_path)
                            count += 1
                        elif os.path.isdir(file_path):
                            shutil.rmtree(file_path)
                            count += 1
                    except Exception as e:
                        print(f"Failed to delete {file_path}: {e}")
        
        # 3. Remove Root Level Transitory Files (e.g., puppeteer config)
        root_temps = glob.glob(os.path.join(os.getcwd(), 'puppeteer-config.json'))
        for f in root_temps:
            try:
                os.remove(f)
                count += 1
            except: pass

        return count

    def export_to_shared(self, filename):
        """Moves a file from output_dir to Android Shared Storage (Downloads)."""
        source = os.path.join(self.output_dir, filename)
        if not os.path.exists(source):
            return False, "File not found"
            
        target_dir = "/storage/emulated/0/Download/DroidMate"
        os.makedirs(target_dir, exist_ok=True)
        
        target = os.path.join(target_dir, filename)
        try:
            shutil.copy2(source, target)
            os.system(f"termux-media-scan '{target}'")
            return True, f"Saved to Downloads/DroidMate/{filename}"
        except Exception as e:
            return False, str(e)

    def get_file_metadata(self, file_uuid):
        conn = get_db_connection()
        file_data = conn.execute('SELECT * FROM files WHERE uuid = ?', (file_uuid,)).fetchone()
        conn.close()
        return dict(file_data) if file_data else None

    def list_files(self):
        conn = get_db_connection()
        files = conn.execute('SELECT * FROM files ORDER BY created_at DESC').fetchall()
        conn.close()
        return [dict(f) for f in files]
