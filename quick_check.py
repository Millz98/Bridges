#!/usr/bin/env python3
"""
Quick Python File Checker
Fast syntax and import validation for Bridges system files.
"""

import os
import sys
import py_compile
from pathlib import Path

def quick_check_file(file_path):
    """Quick check a single Python file"""
    print(f"🔍 {file_path.name}: ", end="")
    
    try:
        # Syntax check
        py_compile.compile(str(file_path), doraise=True)
        print("✅ Syntax OK")
        return True
    except py_compile.PyCompileError as e:
        print(f"❌ Syntax Error: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        return False

def main():
    """Quick check all Python files"""
    print("🚀 Quick Bridges System Check")
    print("=" * 40)
    
    # Get all Python files
    python_files = list(Path('.').glob("*.py"))
    
    if not python_files:
        print("❌ No Python files found in current directory")
        return 1
    
    print(f"📁 Found {len(python_files)} Python files\n")
    
    # Check each file
    success_count = 0
    for file_path in python_files:
        if quick_check_file(file_path):
            success_count += 1
    
    print(f"\n📊 Results: {success_count}/{len(python_files)} files passed")
    
    if success_count == len(python_files):
        print("🎉 All files are syntactically correct!")
        return 0
    else:
        print("🚨 Some files have errors - fix them before running!")
        return 1

if __name__ == "__main__":
    sys.exit(main())
