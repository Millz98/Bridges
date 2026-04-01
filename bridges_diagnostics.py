#!/usr/bin/env python3
"""
Bridges System Diagnostics Tool
Comprehensive health check and validation for Bridges servers.
Used by server operators and Bridges HQ to verify system health after updates.
"""

import os
import sys
import json
import time
import socket
import requests
import subprocess
import importlib
import py_compile
import traceback
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Optional

class BridgesDiagnostics:
    def __init__(self):
        self.project_root = Path(__file__).parent
        self.diagnostic_results = {
            'timestamp': datetime.now().isoformat(),
            'server_id': None,
            'system_info': {},
            'file_validation': {},
            'system_health': {},
            'network_tests': {},
            'performance_metrics': {},
            'overall_status': 'unknown',
            'recommendations': []
        }
        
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
        
        # Files to skip in validation
        self.skip_files = [
            'bridges_diagnostics.py',
            '__pycache__',
            '.git',
            'venv',
            'archiver_storage_'
        ]
        
        # Diagnostic severity levels
        self.severity_levels = {
            'CRITICAL': '🔴',
            'WARNING': '🟡', 
            'INFO': '🔵',
            'SUCCESS': '🟢'
        }
    
    def log_diagnostic(self, category: str, test_name: str, status: str, 
                       details: str = "", severity: str = "INFO"):
        """Log diagnostic results with consistent formatting"""
        if category not in self.diagnostic_results:
            self.diagnostic_results[category] = {}
        
        self.diagnostic_results[category][test_name] = {
            'status': status,
            'details': details,
            'severity': severity,
            'timestamp': datetime.now().isoformat()
        }
        
        # Print with emoji and formatting
        emoji = self.severity_levels.get(severity, "⚪")
        print(f"{emoji} {test_name}: {status}")
        if details:
            print(f"    📝 {details}")
    
    def get_system_info(self):
        """Gather basic system information"""
        print("🔍 Gathering System Information...")
        
        try:
            # Python version
            python_version = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
            self.diagnostic_results['system_info']['python_version'] = python_version
            
            # Operating system
            import platform
            os_info = f"{platform.system()} {platform.release()}"
            self.diagnostic_results['system_info']['operating_system'] = os_info
            
            # Current working directory
            cwd = os.getcwd()
            self.diagnostic_results['system_info']['working_directory'] = cwd
            
            # Project root
            self.diagnostic_results['system_info']['project_root'] = str(self.project_root)
            
            # Available disk space
            try:
                statvfs = os.statvfs('.')
                free_space = (statvfs.f_frsize * statvfs.f_bavail) / (1024**3)  # GB
                self.diagnostic_results['system_info']['free_disk_space_gb'] = round(free_space, 2)
            except:
                self.diagnostic_results['system_info']['free_disk_space_gb'] = 'unknown'
            
            # Memory info
            try:
                import psutil
                memory = psutil.virtual_memory()
                self.diagnostic_results['system_info']['total_memory_gb'] = round(memory.total / (1024**3), 2)
                self.diagnostic_results['system_info']['available_memory_gb'] = round(memory.available / (1024**3), 2)
            except ImportError:
                self.diagnostic_results['system_info']['memory_info'] = 'psutil not available'
            
            self.log_diagnostic('system_info', 'System Information', 'Gathered', 
                               f"Python {python_version}, {os_info}", "SUCCESS")
            
        except Exception as e:
            self.log_diagnostic('system_info', 'System Information', 'Failed', 
                               str(e), "CRITICAL")
    
    def validate_python_files(self):
        """Validate all Python files for syntax and basic errors"""
        print("\n🔍 Validating Python Files...")
        
        python_files = []
        for file_path in self.project_root.rglob("*.py"):
            if any(skip in str(file_path) for skip in self.skip_files):
                continue
            python_files.append(file_path)
        
        self.diagnostic_results['file_validation']['total_files'] = len(python_files)
        
        syntax_errors = 0
        import_errors = 0
        dependency_issues = 0
        
        for file_path in python_files:
            file_name = file_path.name
            
            # Syntax validation
            try:
                py_compile.compile(str(file_path), doraise=True)
                syntax_status = "OK"
            except py_compile.PyCompileError as e:
                syntax_status = f"Syntax Error: {e}"
                syntax_errors += 1
            
            # Import validation (basic)
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    source = f.read()
                compile(source, str(file_path), 'exec')
                import_status = "OK"
            except Exception as e:
                import_status = f"Compilation Error: {e}"
                import_errors += 1
            
            # Dependency check
            missing_deps = []
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Check for common imports
                imports_to_check = ['flask', 'requests', 'cryptography']
                for imp in imports_to_check:
                    if f"import {imp}" in content or f"from {imp}" in content:
                        try:
                            importlib.import_module(imp)
                        except ImportError:
                            missing_deps.append(imp)
                
                # Special handling for tkinter (optional GUI dependency)
                if 'tkinter' in content or 'import tkinter' in content:
                    try:
                        importlib.import_module('tkinter')
                        tkinter_status = "Available"
                    except ImportError:
                        tkinter_status = "Not available (GUI features limited)"
                        # Don't count tkinter as a critical missing dependency
                
                if missing_deps:
                    dependency_status = f"Missing: {', '.join(missing_deps)}"
                    dependency_issues += 1
                else:
                    dependency_status = "OK"
                    
            except Exception as e:
                dependency_status = f"Check Error: {e}"
                dependency_issues += 1
            
            # Log results
            if syntax_status == "OK" and import_status == "OK" and dependency_status == "OK":
                self.log_diagnostic('file_validation', file_name, 'PASSED', 
                                   "All checks passed", "SUCCESS")
            else:
                issues = []
                if syntax_status != "OK":
                    issues.append(syntax_status)
                if import_status != "OK":
                    issues.append(import_status)
                if dependency_status != "OK":
                    issues.append(dependency_status)
                
                # Check if this is just a tkinter issue (not critical)
                if len(issues) == 1 and "Missing: tkinter" in str(issues):
                    self.log_diagnostic('file_validation', file_name, 'WARNING', 
                                       "GUI features limited (tkinter not available)", "WARNING")
                else:
                    self.log_diagnostic('file_validation', file_name, 'FAILED', 
                                       "; ".join(issues), "CRITICAL")
        
        # Summary
        total_issues = syntax_errors + import_errors + dependency_issues
        if total_issues == 0:
            self.log_diagnostic('file_validation', 'Summary', 'ALL PASSED', 
                               f"{len(python_files)} files validated successfully", "SUCCESS")
        else:
            self.log_diagnostic('file_validation', 'Summary', 'ISSUES FOUND', 
                               f"{total_issues} issues across {len(python_files)} files", "WARNING")
    
    def check_system_health(self):
        """Check system health and configuration"""
        print("\n🔍 Checking System Health...")
        
        # Check for server ID file
        server_id_file = self.project_root / ".bridge_server_id"
        if server_id_file.exists():
            try:
                with open(server_id_file, 'r') as f:
                    server_id = f.read().strip()
                self.diagnostic_results['server_id'] = server_id
                self.log_diagnostic('system_health', 'Server ID', 'Found', 
                                   f"Server ID: {server_id}", "SUCCESS")
            except Exception as e:
                self.log_diagnostic('system_health', 'Server ID', 'Error', 
                                   f"Could not read: {e}", "WARNING")
        else:
            self.log_diagnostic('system_health', 'Server ID', 'Missing', 
                               "No server ID file found", "WARNING")
        
        # Check for archiver storage
        archiver_folders = list(self.project_root.glob("archiver_storage_*"))
        if archiver_folders:
            self.log_diagnostic('system_health', 'Archiver Storage', 'Found', 
                               f"{len(archiver_folders)} storage folder(s)", "SUCCESS")
        else:
            self.log_diagnostic('system_health', 'Archiver Storage', 'Missing', 
                               "No archiver storage folders found", "WARNING")
        
        # Check for requirements.txt
        requirements_file = self.project_root / "requirements.txt"
        if requirements_file.exists():
            self.log_diagnostic('system_health', 'Requirements File', 'Found', 
                               "Dependencies file present", "SUCCESS")
        else:
            self.log_diagnostic('system_health', 'Requirements File', 'Missing', 
                               "No requirements.txt found", "WARNING")
        
        # Check for .gitignore
        gitignore_file = self.project_root / ".gitignore"
        if gitignore_file.exists():
            self.log_diagnostic('system_health', 'Git Configuration', 'Found', 
                               ".gitignore present", "SUCCESS")
        else:
            self.log_diagnostic('system_health', 'Git Configuration', 'Missing', 
                               "No .gitignore found", "INFO")
    
    def test_network_connectivity(self):
        """Test network connectivity and server status"""
        print("\n🔍 Testing Network Connectivity...")
        
        # Test local server (if running)
        try:
            response = requests.get("http://127.0.0.1:8080/", timeout=5)
            if response.status_code == 200:
                self.log_diagnostic('network_tests', 'Local Server', 'Running', 
                                   f"Port 8080 responding (Status: {response.status_code})", "SUCCESS")
                
                # Try to parse server info
                try:
                    server_info = response.json()
                    if 'server_id' in server_info:
                        self.diagnostic_results['server_id'] = server_info['server_id']
                except:
                    pass
            else:
                self.log_diagnostic('network_tests', 'Local Server', 'Error', 
                                   f"Port 8080 responding with status {response.status_code}", "WARNING")
        except requests.exceptions.ConnectionError:
            self.log_diagnostic('network_tests', 'Local Server', 'Not Running', 
                               "Port 8080 not accessible", "INFO")
        except Exception as e:
            self.log_diagnostic('network_tests', 'Local Server', 'Error', 
                               str(e), "WARNING")
        
        # Test update server (if running)
        try:
            response = requests.get("http://127.0.0.1:5000/", timeout=5)
            if response.status_code == 200:
                self.log_diagnostic('network_tests', 'Update Server', 'Running', 
                                   f"Port 5000 responding (Status: {response.status_code})", "SUCCESS")
            else:
                self.log_diagnostic('network_tests', 'Update Server', 'Error', 
                                   f"Port 5000 responding with status {response.status_code}", "WARNING")
        except requests.exceptions.ConnectionError:
            self.log_diagnostic('network_tests', 'Update Server', 'Not Running', 
                               "Port 5000 not accessible", "INFO")
        except Exception as e:
            self.log_diagnostic('network_tests', 'Update Server', 'Error', 
                               str(e), "WARNING")
        
        # Test external connectivity
        try:
            response = requests.get("https://httpbin.org/get", timeout=10)
            if response.status_code == 200:
                self.log_diagnostic('network_tests', 'External Connectivity', 'Working', 
                                   "Internet access confirmed", "SUCCESS")
            else:
                self.log_diagnostic('network_tests', 'External Connectivity', 'Limited', 
                                   f"External request returned status {response.status_code}", "WARNING")
        except Exception as e:
            self.log_diagnostic('network_tests', 'External Connectivity', 'Failed', 
                               f"No internet access: {e}", "WARNING")
    
    def check_performance_metrics(self):
        """Check system performance and resource usage"""
        print("\n🔍 Checking Performance Metrics...")
        
        # File sizes
        total_size = 0
        large_files = []
        
        for py_file in self.project_root.glob("*.py"):
            size = py_file.stat().st_size
            total_size += size
            if size > 50000:  # 50KB
                large_files.append((py_file.name, size))
        
        self.diagnostic_results['performance_metrics']['total_python_size_kb'] = round(total_size / 1024, 2)
        
        if large_files:
            large_files_info = ", ".join([f"{name} ({size/1024:.1f}KB)" for name, size in large_files])
            self.log_diagnostic('performance_metrics', 'File Sizes', 'Large Files', 
                               large_files_info, "INFO")
        else:
            self.log_diagnostic('performance_metrics', 'File Sizes', 'Normal', 
                               f"Total: {total_size/1024:.1f}KB", "SUCCESS")
        
        # Check for potential performance issues
        try:
            import psutil
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            
            if cpu_percent > 80:
                self.log_diagnostic('performance_metrics', 'CPU Usage', 'High', 
                                   f"CPU: {cpu_percent}%", "WARNING")
            else:
                self.log_diagnostic('performance_metrics', 'CPU Usage', 'Normal', 
                                   f"CPU: {cpu_percent}%", "SUCCESS")
            
            if memory.percent > 80:
                self.log_diagnostic('performance_metrics', 'Memory Usage', 'High', 
                                   f"Memory: {memory.percent}%", "WARNING")
            else:
                self.log_diagnostic('performance_metrics', 'Memory Usage', 'Normal', 
                                   f"Memory: {memory.percent}%", "SUCCESS")
                
        except ImportError:
            self.log_diagnostic('performance_metrics', 'System Metrics', 'Unavailable', 
                               "psutil not installed", "INFO")
    
    def generate_recommendations(self):
        """Generate actionable recommendations based on diagnostic results"""
        print("\n💡 Generating Recommendations...")
        
        recommendations = []
        
        # Check file validation results
        file_validation = self.diagnostic_results.get('file_validation', {})
        if 'Summary' in file_validation:
            summary = file_validation['Summary']
            if summary['status'] != 'ALL PASSED':
                recommendations.append("Fix Python file validation errors before running the system")
        
        # Check system health
        system_health = self.diagnostic_results.get('system_health', {})
        if 'Server ID' in system_health and system_health['Server ID']['status'] == 'Missing':
            recommendations.append("Start the Bridges server to generate a server ID")
        
        # Check network status
        network_tests = self.diagnostic_results.get('network_tests', {})
        if 'Local Server' in network_tests and network_tests['Local Server']['status'] == 'Not Running':
            recommendations.append("Start the Bridges server: python3 bridges.py")
        
        # Check dependencies
        if 'Missing dependencies' in str(self.diagnostic_results):
            recommendations.append("Install missing dependencies: pip install -r requirements.txt")
        
        # Add general recommendations
        if not recommendations:
            recommendations.append("System appears healthy - ready to run")
        
        recommendations.append("Run diagnostics after any system updates")
        recommendations.append("Contact Bridges HQ support if issues persist")
        
        self.diagnostic_results['recommendations'] = recommendations
        
        for i, rec in enumerate(recommendations, 1):
            print(f"   {i}. {rec}")
    
    def determine_overall_status(self):
        """Determine overall system status based on diagnostic results"""
        print("\n📊 Determining Overall Status...")
        
        # Count issues by severity
        critical_count = 0
        warning_count = 0
        
        for category in self.diagnostic_results.values():
            if isinstance(category, dict):
                for test_name, test_data in category.items():
                    if isinstance(test_data, dict) and 'severity' in test_data:
                        if test_data['severity'] == 'CRITICAL':
                            critical_count += 1
                        elif test_data['severity'] == 'WARNING':
                            warning_count += 1
        
        # Determine overall status
        if critical_count > 0:
            status = "CRITICAL"
            emoji = "🔴"
        elif warning_count > 0:
            status = "WARNING"
            emoji = "🟡"
        else:
            status = "HEALTHY"
            emoji = "🟢"
        
        self.diagnostic_results['overall_status'] = status
        
        print(f"{emoji} Overall System Status: {status}")
        if critical_count > 0:
            print(f"   🔴 Critical Issues: {critical_count}")
        if warning_count > 0:
            print(f"   🟡 Warnings: {warning_count}")
        
        return status
    
    def consolidate_old_reports(self):
        """Consolidate old diagnostic reports into the current one before cleanup"""
        try:
            # Find all diagnostic report files
            all_reports = list(self.project_root.glob("bridges_diagnostics_*.json"))
            
            if len(all_reports) <= 1:
                return  # No old reports to consolidate
            
            # Sort by modification time (oldest first)
            all_reports.sort(key=lambda x: x.stat().st_mtime)
            
            # The current report is the newest one (just created)
            current_report = all_reports[-1]
            old_reports = all_reports[:-1]
            
            if not old_reports:
                return
            
            print(f"📊 Consolidating {len(old_reports)} old diagnostic reports...")
            
            # Initialize history tracking in current report
            if 'diagnostic_history' not in self.diagnostic_results:
                self.diagnostic_results['diagnostic_history'] = []
            
            # Load and consolidate old reports
            consolidated_count = 0
            for old_report in old_reports:
                try:
                    with open(old_report, 'r') as f:
                        old_data = json.load(f)
                    
                    # Extract key information from old report
                    history_entry = {
                        'timestamp': old_data.get('timestamp', 'unknown'),
                        'overall_status': old_data.get('overall_status', 'unknown'),
                        'server_id': old_data.get('server_id', 'unknown'),
                        'summary': {
                            'file_validation': old_data.get('file_validation', {}).get('Summary', {}).get('status', 'unknown'),
                            'system_health': 'OK' if old_data.get('system_health', {}).get('Server ID', {}).get('status') == 'Found' else 'Issues',
                            'network_status': 'OK' if old_data.get('network_tests', {}).get('Local Server', {}).get('status') == 'Running' else 'Issues'
                        },
                        'key_issues': []
                    }
                    
                    # Identify key issues from old report
                    for category, data in old_data.items():
                        if isinstance(data, dict):
                            for test_name, test_data in data.items():
                                if isinstance(test_data, dict) and test_data.get('severity') == 'CRITICAL':
                                    history_entry['key_issues'].append(f"{category}: {test_name}")
                    
                    # Add to history
                    self.diagnostic_results['diagnostic_history'].append(history_entry)
                    consolidated_count += 1
                    
                except Exception as e:
                    print(f"⚠️  Could not consolidate {old_report.name}: {e}")
            
            print(f"📈 Consolidated {consolidated_count} historical diagnostic reports")
            
            # Update current report with consolidated data
            self.diagnostic_results['consolidation_info'] = {
                'consolidated_at': datetime.now().isoformat(),
                'reports_consolidated': consolidated_count,
                'total_history_entries': len(self.diagnostic_results['diagnostic_history'])
            }
            
        except Exception as e:
            print(f"⚠️  Report consolidation failed: {e}")
    
    def cleanup_old_reports(self, keep_reports=1):
        """Remove old diagnostic report files, keeping only the specified number of most recent ones"""
        try:
            # Find all diagnostic report files
            report_files = list(self.project_root.glob("bridges_diagnostics_*.json"))
            
            if len(report_files) > keep_reports:
                # Sort by modification time (oldest first)
                report_files.sort(key=lambda x: x.stat().st_mtime)
                
                # Keep the newest files, delete the rest
                files_to_delete = report_files[:-keep_reports]
                
                for old_file in files_to_delete:
                    try:
                        old_file.unlink()
                        print(f"🗑️  Cleaned up old report: {old_file.name}")
                    except Exception as e:
                        print(f"⚠️  Could not delete {old_file.name}: {e}")
                
                print(f"🧹 Cleaned up {len(files_to_delete)} old diagnostic reports")
                print(f"📁 Keeping {keep_reports} most recent report(s)")
                print(f"📊 Historical data preserved in current report")
            
        except Exception as e:
            print(f"⚠️  Cleanup failed: {e}")
    
    def cleanup_old_reports_simple(self, keep_reports=1):
        """Simple cleanup without consolidation - just delete old files"""
        try:
            # Find all diagnostic report files
            report_files = list(self.project_root.glob("bridges_diagnostics_*.json"))
            
            if len(report_files) > keep_reports:
                # Sort by modification time (oldest first)
                report_files.sort(key=lambda x: x.stat().st_mtime)
                
                # Keep the newest files, delete the rest
                files_to_delete = report_files[:-keep_reports]
                
                for old_file in files_to_delete:
                    try:
                        old_file.unlink()
                        print(f"🗑️  Cleaned up old report: {old_file.name}")
                    except Exception as e:
                        print(f"⚠️  Could not delete {old_file.name}: {e}")
                
                print(f"🧹 Cleaned up {len(files_to_delete)} old diagnostic reports")
                print(f"📁 Keeping {keep_reports} most recent report(s)")
            
        except Exception as e:
            print(f"⚠️  Simple cleanup failed: {e}")
    
    def save_diagnostic_report(self):
        """Save diagnostic results to a JSON file and clean up old ones"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        report_file = f"bridges_diagnostics_{timestamp}.json"
        
        try:
            with open(report_file, 'w') as f:
                json.dump(self.diagnostic_results, f, indent=2)
            
            print(f"\n💾 Diagnostic report saved: {report_file}")
            
            # Now consolidate old reports into this new one
            self.consolidate_old_reports()
            
            # Save the consolidated data back to the file
            with open(report_file, 'w') as f:
                json.dump(self.diagnostic_results, f, indent=2)
            
            # Clean up old reports after consolidation
            self.cleanup_old_reports_simple(keep_reports=1)
            
            return report_file
        except Exception as e:
            print(f"\n❌ Failed to save report: {e}")
            return None
    
    def run_diagnostics(self):
        """Run complete diagnostic suite"""
        print("🚀 BRIDGES SYSTEM DIAGNOSTICS")
        print("=" * 50)
        print(f"🔍 Starting diagnostics at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 50)
        
        try:
            # Run all diagnostic tests
            self.get_system_info()
            self.validate_python_files()
            self.check_system_health()
            self.test_network_connectivity()
            self.check_performance_metrics()
            
            # Generate final results
            self.generate_recommendations()
            self.determine_overall_status()
            
            # Save report
            report_file = self.save_diagnostic_report()
            
            print("\n" + "=" * 50)
            print("🎯 DIAGNOSTICS COMPLETE")
            print("=" * 50)
            
            if report_file:
                print(f"📄 Full report saved to: {report_file}")
            
            return self.diagnostic_results['overall_status'] != 'CRITICAL'
            
        except KeyboardInterrupt:
            print("\n\n⏹️  Diagnostics interrupted by user")
            return False
        except Exception as e:
            print(f"\n❌ Diagnostics failed with unexpected error: {e}")
            traceback.print_exc()
            return False

def main():
    """Main diagnostic function"""
    import argparse
    
    # Parse command line arguments
    parser = argparse.ArgumentParser(description='Bridges System Diagnostics Tool')
    parser.add_argument('--keep-reports', type=int, default=1, 
                       help='Number of recent diagnostic reports to keep (default: 1)')
    parser.add_argument('--no-cleanup', action='store_true',
                       help='Disable automatic cleanup of old reports')
    parser.add_argument('--no-consolidate', action='store_true',
                       help='Disable consolidation of old reports (just delete them)')
    parser.add_argument('--quiet', action='store_true',
                       help='Reduce output verbosity')
    
    args = parser.parse_args()
    
    diagnostics = BridgesDiagnostics()
    
    try:
        success = diagnostics.run_diagnostics()
        
        # Customize cleanup behavior
        if not args.no_cleanup:
            if args.no_consolidate:
                # Just clean up without consolidation
                diagnostics.cleanup_old_reports_simple(keep_reports=args.keep_reports)
            else:
                # Consolidate and then clean up
                diagnostics.cleanup_old_reports(keep_reports=args.keep_reports)
        
        if success:
            print("\n🎉 System diagnostics completed successfully!")
            print("   The Bridges system appears ready for operation.")
        else:
            print("\n🚨 System diagnostics found critical issues!")
            print("   Please review the recommendations above.")
        
        return 0 if success else 1
        
    except Exception as e:
        print(f"\n❌ Diagnostic tool failed: {e}")
        traceback.print_exc()
        return 1

if __name__ == "__main__":
    sys.exit(main())
