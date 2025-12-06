import bpy
import sys
import os
import argparse
import json

# Add repo root to path so we can import draft_renderer
# Assuming this script runs from worker/blender_scripts/ or repo root? 
# We'll try to find the 'draft_renderer.py' in the parent-of-parent-of-script (repo root) or just adjacent.
# Script is in worker/blender_scripts/bake.py
# Repo root is ../../
repo_root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.append(repo_root)

try:
    from draft_renderer import Renderer
except ImportError:
    print("Could not import draft_renderer. Make sure it is in the python path.")
    sys.exit(1)

def main():
    # Parse args after "--"
    if "--" in sys.argv:
        args_start = sys.argv.index("--") + 1
        argv = sys.argv[args_start:]
    else:
        argv = []

    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Input .blend file")
    parser.add_argument("--output", required=True, help="Output directory")
    args = parser.parse_args(argv)

    print(f"Opening {args.input}")
    bpy.ops.wm.open_mainfile(filepath=args.input)

    # Config for renderer
    config = {
        "render": {
            "enabled": True,
            "max_samples": 16,
            "gltf_export": True,
            "gltf_settings": {
                "format": "GLB",
                "bake_channels": {
                    "diffuse": True,
                    "roughness": True, # Enable basic maps
                    "normal": True
                }
            }
        },
        "grout": {"enabled": False} # Default off for generic
    }

    renderer = Renderer(config)
    
    # 1. Bake/Render
    # draft_renderer has export_gltf causing the bake
    print("Starting GLTF export (with baking)...")
    success = renderer.export_gltf(os.path.join(args.output, "scene"))
    
    if not success:
        print("Export failed.")
        sys.exit(1)
        
    print("Export success.")

if __name__ == "__main__":
    main()
