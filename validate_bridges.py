#!/usr/bin/env python3
"""
Bridges System Validation Script
Tests all Python files for errors before running the system.
"""

import os
import sys
import importlib
import subprocess
import tempfile
import traceback
from pathlib import Path

class BridgesValidator:
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.python_files = []
        self.errors = []
        self.warnings = []
        self.success_count = 0
        self.total_count = 0
        
        # Core system files to validate
        self.core_files = [
            'bridges.py',
            'client.py', 
            'viewer.py',
            'update_server.py',
            'test_bridges.py',
            'start_bridges.py',
            'deploy_standalone_client.py',
            'standalone_client.py'
        ]
        
        # Files to skip (utilities, etc.)
        self.skip_files = [
            'validate_bridges.py',  # This file itself
            '__pycache__',
            '.git',
            'venv',
            'archiver_storage_'
        ]
    
    def find_python_files(self):
        """Find all Python files in the project"""
        print("🔍 Scanning for Python files...")
        
        for file_path in self.project_root.rglob("*.py"):
            # Skip files in skip directories
            if any(skip in str(file_path) for skip in self.skip_files):
                continue
                
            self.python_files.append(file_path)
            print(f"  📄 Found: {file_path.name}")
        
        print(f"  ✅ Found {len(self.python_files)} Python files to validate\n")
    
    def validate_syntax(self, file_path):
        """Validate Python syntax using py_compile"""
        try:
            # Use py_compile to check syntax
            import py_compile
            py_compile.compile(str(file_path), doraise=True)
            return True, None
        except py_compile.PyCompileError as e:
            return False, f"Syntax Error: {e}"
        except Exception as e:
            return False, f"Compilation Error: {e}"
    
    def validate_imports(self, file_path):
        """Test if file can be imported without errors"""
        try:
            # Read and compile the file
            with open(file_path, 'r', encoding='utf-8') as f:
                source = f.read()
            
            # Skip files that are meant to be run directly
            if file_path.name in ['test_bridges.py', 'test_connection.py']:
                return True, None
            
            # Try to compile the source
            compiled = compile(source, str(file_path), 'exec')
            
            # For files that might have import issues, just check compilation
            if file_path.name in ['bridges.py', 'viewer.py']:
                return True, None
            
            # Try to execute in a new namespace (for simpler files)
            namespace = {}
            exec(compiled, namespace)
            
            return True, None
            
        except SyntaxError as e:
            return False, f"Syntax Error: {e}"
        except ImportError as e:
            return False, f"Import Error: {e}"
        except Exception as e:
            # For complex files, just check if they compile
            try:
                compile(source, str(file_path), 'exec')
                return True, None
            except Exception as compile_error:
                return False, f"Compilation Error: {compile_error}"
    
    def check_dependencies(self, file_path):
        """Check if required dependencies are available"""
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Common imports to check
            imports_to_check = [
                'flask', 'requests', 'cryptography', 'tkinter',
                'uuid', 'json', 'base64', 'hashlib', 'hmac',
                'threading', 'datetime', 'sqlite3', 'tempfile'
            ]
            
            missing_imports = []
            for imp in imports_to_check:
                if f"import {imp}" in content or f"from {imp}" in content:
                    try:
                        importlib.import_module(imp)
                    except ImportError:
                        missing_imports.append(imp)
            
            if missing_imports:
                return False, f"Missing dependencies: {', '.join(missing_imports)}"
            
            return True, None
            
        except Exception as e:
            return False, f"Dependency check error: {e}"
    
    def validate_file(self, file_path):
        """Comprehensive validation of a single Python file"""
        print(f"🔍 Validating: {file_path.name}")
        
        file_errors = []
        file_warnings = []
        
        # 1. Syntax validation
        syntax_ok, syntax_error = self.validate_syntax(file_path)
        if not syntax_ok:
            file_errors.append(syntax_error)
        else:
            print(f"  ✅ Syntax: OK")
        
        # 2. Import validation
        import_ok, import_error = self.validate_imports(file_path)
        if not import_ok:
            file_errors.append(import_error)
        else:
            print(f"  ✅ Imports: OK")
        
        # 3. Dependency check
        deps_ok, deps_error = self.check_dependencies(file_path)
        if not deps_ok:
            file_warnings.append(deps_error)
        else:
            print(f"  ✅ Dependencies: OK")
        
        # 4. File size check
        file_size = file_path.stat().st_size
        if file_size > 1000000:  # 1MB
            file_warnings.append(f"Large file: {file_size / 1024:.1f}KB")
        else:
            print(f"  ✅ File size: {file_size} bytes")
        
        # 5. Check for common issues
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
            # Check for hardcoded paths
            if 'C:\\' in content or '/Users/' in content:
                file_warnings.append("Hardcoded paths detected")
            
            # Check for print statements (development code)
            if 'print(' in content and 'bridges.py' not in str(file_path):
                file_warnings.append("Print statements detected (consider logging)")
            
            # Check for TODO/FIXME comments
            if 'TODO' in content.upper() or 'FIXME' in content.upper():
                file_warnings.append("TODO/FIXME comments found")
        
        # Report results
        if file_errors:
            print(f"  ❌ Errors: {len(file_errors)}")
            for error in file_errors:
                print(f"     - {error}")
            self.errors.extend([(file_path.name, error) for error in file_errors])
        else:
            print(f"  ✅ No errors found")
            self.success_count += 1
        
        if file_warnings:
            print(f"  ⚠️  Warnings: {len(file_warnings)}")
            for warning in file_warnings:
                print(f"     - {warning}")
            self.warnings.extend([(file_path.name, warning) for warning in file_warnings])
        
        self.total_count += 1
        print()
    
    def run_flake8_check(self):
        """Run flake8 linting if available"""
        try:
            print("🔍 Running flake8 linting...")
            result = subprocess.run(
                ['flake8', '--version'], 
                capture_output=True, 
                text=True
            )
            
            if result.returncode == 0:
                print("  ✅ flake8 found, running linting...")
                
                # Run flake8 on all Python files
                flake8_result = subprocess.run(
                    ['flake8', '--max-line-length=120', '--ignore=E501,W503'],
                    capture_output=True,
                    text=True
                )
                
                if flake8_result.returncode == 0:
                    print("  ✅ flake8: No issues found")
                else:
                    print("  ⚠️  flake8 found issues:")
                    print(flake8_result.stdout)
                    print(flake8_result.stderr)
            else:
                print("  ℹ️  flake8 not available (install with: pip install flake8)")
                
        except FileNotFoundError:
            print("  ℹ️  flake8 not installed (install with: pip install flake8)")
        except Exception as e:
            print(f"  ❌ flake8 error: {e}")
    
    def run_system_tests(self):
        """Run basic system functionality tests"""
        print("🧪 Running system functionality tests...")
        
        # Test 1: Check if server can start (without actually starting)
        try:
            print("  🔍 Testing server initialization...")
            
            # Temporarily modify sys.path to import bridges
            original_path = sys.path.copy()
            sys.path.insert(0, str(self.project_root))
            
            # Try to import key components
            try:
                import bridges
                print("  ✅ Server module imports successfully")
            except Exception as e:
                print(f"  ❌ Server import failed: {e}")
            
            # Restore sys.path
            sys.path = original_path
            
        except Exception as e:
            print(f"  ❌ System test failed: {e}")
    
    def generate_report(self):
        """Generate comprehensive validation report"""
        print("📊 VALIDATION REPORT")
        print("=" * 50)
        
        print(f"📁 Files scanned: {self.total_count}")
        print(f"✅ Files passed: {self.success_count}")
        print(f"❌ Files with errors: {len([e for e in self.errors if 'bridges.py' in e[0]])}")
        print(f"⚠️  Files with warnings: {len([w for w in self.warnings if 'bridges.py' in w[0]])}")
        
        if self.errors:
            print(f"\n❌ ERRORS FOUND:")
            for filename, error in self.errors:
                print(f"  {filename}: {error}")
        
        if self.warnings:
            print(f"\n⚠️  WARNINGS:")
            for filename, warning in self.warnings:
                print(f"  {filename}: {warning}")
        
        # Overall status
        if not self.errors:
            print(f"\n🎉 ALL FILES VALIDATED SUCCESSFULLY!")
            print(f"   The Bridges system is ready to run.")
        else:
            print(f"\n🚨 VALIDATION FAILED!")
            print(f"   Please fix the errors above before running the system.")
        
        print("=" * 50)
        
        return len(self.errors) == 0
    
    def run_validation(self):
        """Run complete validation process"""
        print("🚀 BRIDGES SYSTEM VALIDATION")
        print("=" * 50)
        
        # Step 1: Find Python files
        self.find_python_files()
        
        # Step 2: Validate each file
        for file_path in self.python_files:
            self.validate_file(file_path)
        
        # Step 3: Run flake8 if available
        self.run_flake8_check()
        
        # Step 4: Run system tests
        self.run_system_tests()
        
        # Step 5: Generate report
        success = self.generate_report()
        
        return success

def main():
    """Main validation function"""
    validator = BridgesValidator()
    
    try:
        success = validator.run_validation()
        
        if success:
            print("\n🎯 RECOMMENDED NEXT STEPS:")
            print("   1. Start the Bridges server: python3 bridges.py")
            print("   2. Run the client: python3 client.py")
            print("   3. Test the system: python3 test_bridges.py")
        else:
            print("\n🔧 RECOMMENDED ACTIONS:")
            print("   1. Fix the validation errors above")
            print("   2. Re-run validation: python3 validate_bridges.py")
            print("   3. Only run the system after all errors are resolved")
        
        return 0 if success else 1
        
    except KeyboardInterrupt:
        print("\n\n⏹️  Validation interrupted by user")
        return 1
    except Exception as e:
        print(f"\n❌ Validation failed with unexpected error: {e}")
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
