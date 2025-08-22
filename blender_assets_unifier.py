"""
Blender Assets Unification Script
Oliver Villar (Blendtuts.es)

This script scans .blend files for assets and copies files containing assets 
to a unified output folder with organized logging.
"""

import os
import subprocess
import shutil
import glob
from datetime import datetime
from pathlib import Path


# CONFIGURATION VARIABLES - Modify these paths as needed
BLENDER_EXECUTABLE = r"C:\Program Files\Blender Foundation\Blender 4.5\blender.exe" #Path to your blender executable
SCAN_FOLDER = r"" #Folder path to scan (will scan subfolders too)
UNIFIED_ASSETS_FOLDER = r"" #Folder path to copy all found .blend files containing assets


def create_timestamped_log_folder():
    """Create a timestamped folder inside Logs directory for this scan session."""
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
    logs_dir = Path("Logs")
    logs_dir.mkdir(exist_ok=True)
    
    session_log_dir = logs_dir / timestamp
    session_log_dir.mkdir(exist_ok=True)
    
    return session_log_dir


def find_blend_files(scan_folder):
    """Find all .blend files recursively in the scan folder."""
    blend_files = []
    scan_path = Path(scan_folder)
    
    if not scan_path.exists():
        raise FileNotFoundError(f"Scan folder does not exist: {scan_folder}")
    
    for blend_file in scan_path.rglob("*.blend"):
        blend_files.append(str(blend_file))
    
    return blend_files


def create_asset_detection_script():
    """Create the Blender Python script that detects assets in the scene."""
    script_content = '''
import bpy
import sys

def has_assets():
    """Check if the current blend file contains any assets."""
    # Check for asset-marked objects
    for obj in bpy.data.objects:
        if hasattr(obj, 'asset_data') and obj.asset_data:
            return True
    
    # Check for asset-marked materials
    for mat in bpy.data.materials:
        if hasattr(mat, 'asset_data') and mat.asset_data:
            return True
    
    # Check for asset-marked node groups
    for ng in bpy.data.node_groups:
        if hasattr(ng, 'asset_data') and ng.asset_data:
            return True
    
    # Check for asset-marked meshes
    for mesh in bpy.data.meshes:
        if hasattr(mesh, 'asset_data') and mesh.asset_data:
            return True
    
    # Check for asset-marked collections
    for collection in bpy.data.collections:
        if hasattr(collection, 'asset_data') and collection.asset_data:
            return True
    
    # Check for asset-marked textures
    for tex in bpy.data.textures:
        if hasattr(tex, 'asset_data') and tex.asset_data:
            return True
    
    # Check for asset-marked worlds
    for world in bpy.data.worlds:
        if hasattr(world, 'asset_data') and world.asset_data:
            return True
    
    return False

# Check for assets and exit with appropriate code
if has_assets():
    print("ASSETS_FOUND")
    sys.exit(0)
else:
    print("NO_ASSETS")
    sys.exit(1)
'''
    
    script_path = Path("temp_asset_checker.py")
    with open(script_path, 'w') as f:
        f.write(script_content)
    
    return script_path


def scan_blend_file_for_assets(blend_file_path, blender_executable):
    """Scan a single .blend file for assets using Blender in background mode."""
    script_path = create_asset_detection_script()
    
    try:
        cmd = [
            blender_executable,
            "--background",
            blend_file_path,
            "--python",
            str(script_path)
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60
        )
        
        # Check if assets were found based on exit code
        has_assets = result.returncode == 0
        
        return has_assets, None
        
    except subprocess.TimeoutExpired:
        return False, "Timeout"
    except Exception as e:
        return False, str(e)
    finally:
        # Clean up temp script
        if script_path.exists():
            script_path.unlink()


def copy_file_with_conflict_resolution(src_path, dest_folder):
    """Copy file to destination folder, handling naming conflicts."""
    src_file = Path(src_path)
    dest_folder = Path(dest_folder)
    dest_folder.mkdir(parents=True, exist_ok=True)
    
    dest_path = dest_folder / src_file.name
    
    # Handle naming conflicts
    counter = 1
    while dest_path.exists():
        name_parts = src_file.stem, counter, src_file.suffix
        new_name = f"{name_parts[0]}_{name_parts[1]}{name_parts[2]}"
        dest_path = dest_folder / new_name
        counter += 1
    
    shutil.copy2(src_path, dest_path)
    return dest_path


def write_log_file(log_dir, filename, content_list):
    """Write a list of items to a log file."""
    log_path = log_dir / filename
    with open(log_path, 'w', encoding='utf-8') as f:
        for item in content_list:
            f.write(f"{item}\n")


def main():
    """Main function to execute the asset unification process."""
    print("=== Blender Assets Unification Script ===")
    print(f"Scan folder: {SCAN_FOLDER}")
    print(f"Unified assets folder: {UNIFIED_ASSETS_FOLDER}")
    print(f"Blender executable: {BLENDER_EXECUTABLE}")
    print()
    
    # Validate configuration
    if not Path(BLENDER_EXECUTABLE).exists():
        print(f"ERROR: Blender executable not found at: {BLENDER_EXECUTABLE}")
        return
    
    if not Path(SCAN_FOLDER).exists():
        print(f"ERROR: Scan folder not found at: {SCAN_FOLDER}")
        return
    
    # Create timestamped log folder
    log_dir = create_timestamped_log_folder()
    print(f"Log folder created: {log_dir}")
    
    # Find all .blend files
    print("Finding .blend files...")
    try:
        blend_files = find_blend_files(SCAN_FOLDER)
        print(f"Found {len(blend_files)} .blend files")
    except Exception as e:
        print(f"ERROR finding .blend files: {e}")
        return
    
    # Write list of all found .blend files
    write_log_file(log_dir, "blend_files_list.txt", blend_files)
    
    # Scan files for assets
    files_with_assets = []
    error_files = []
    
    print("\nScanning files for assets...")
    for i, blend_file in enumerate(blend_files, 1):
        print(f"Scanning {i}/{len(blend_files)}: {Path(blend_file).name}")
        
        has_assets, error = scan_blend_file_for_assets(blend_file, BLENDER_EXECUTABLE)
        
        if error:
            error_entry = f"{blend_file} - ERROR: {error}"
            error_files.append(error_entry)
            print(f"  ERROR: {error}")
        elif has_assets:
            files_with_assets.append(blend_file)
            print(f"  ✓ Assets found!")
        else:
            print(f"  No assets")
    
    # Write log files
    write_log_file(log_dir, "assets_found.txt", files_with_assets)
    write_log_file(log_dir, "error_log.txt", error_files)
    
    # Copy files with assets to unified folder
    print(f"\nCopying {len(files_with_assets)} files with assets...")
    copied_files = []
    
    for blend_file in files_with_assets:
        try:
            dest_path = copy_file_with_conflict_resolution(blend_file, UNIFIED_ASSETS_FOLDER)
            copied_files.append(f"{blend_file} -> {dest_path}")
            print(f"  Copied: {Path(blend_file).name}")
        except Exception as e:
            error_entry = f"{blend_file} - COPY ERROR: {e}"
            error_files.append(error_entry)
            print(f"  COPY ERROR: {e}")
    
    # Update error log if there were copy errors
    if error_files:
        write_log_file(log_dir, "error_log.txt", error_files)
    
    # Print summary
    print("\n=== SCAN COMPLETE ===")
    print(f"Total .blend files scanned: {len(blend_files)}")
    print(f"Files with assets found: {len(files_with_assets)}")
    print(f"Files copied to unified folder: {len(copied_files)}")
    print(f"Errors encountered: {len(error_files)}")
    print(f"Logs saved to: {log_dir}")


if __name__ == "__main__":
    main()