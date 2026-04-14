#!/usr/bin/env python3
"""
M13: NL2SQL Demo Startup Script
One-click demo for the complete NL2SQL system.
"""
import os
import sys
import time
import json
import signal
import subprocess
import threading
import webbrowser
import socket
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime

project_root = Path(__file__).parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))


class NL2SQLDemo:
    """NL2SQL Demo Manager."""
    
    def __init__(self):
        self.project_root = project_root
        self.api_process: Optional[subprocess.Popen] = None
        self.frontend_process: Optional[subprocess.Popen] = None
        self.api_url = "http://localhost:8000"
        self.frontend_url = "http://localhost:8501"
        self.api_port = 8000
        self.frontend_port = 8501
        self.start_time = time.time()
    
    def print_banner(self):
        """Print demo banner."""
        print("\n" + "=" * 60)
        print("  NL2SQL Demo - M13 Deployment")
        print("  One-Click End-to-End Demo")
        print("=" * 60)
        print()
    
    def is_port_in_use(self, port: int) -> bool:
        """Check if a port is in use."""
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            return s.connect_ex(('localhost', port)) == 0
    
    def kill_process_on_port(self, port: int) -> bool:
        """Kill process using the specified port."""
        try:
            result = subprocess.run(
                ["lsof", "-ti", f":{port}"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0 and result.stdout.strip():
                pids = result.stdout.strip().split('\n')
                for pid in pids:
                    try:
                        os.kill(int(pid), signal.SIGTERM)
                        print(f"  Killed process {pid} on port {port}")
                    except ProcessLookupError:
                        pass
                time.sleep(1)
                return True
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        
        try:
            result = subprocess.run(
                ["fuser", "-k", f"{port}/tcp"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode == 0:
                time.sleep(1)
                return True
        except (subprocess.TimeoutExpired, FileNotFoundError):
            pass
        
        return False
    
    def check_and_free_ports(self) -> bool:
        """Check and free required ports."""
        print("🔍 Checking ports...")
        
        ports_to_check = [self.api_port, self.frontend_port]
        ports_in_use = []
        
        for port in ports_to_check:
            if self.is_port_in_use(port):
                ports_in_use.append(port)
        
        if ports_in_use:
            print(f"  ⚠️  Ports in use: {ports_in_use}")
            print("  Attempting to free ports...")
            
            for port in ports_in_use:
                if self.kill_process_on_port(port):
                    print(f"  ✓ Freed port {port}")
                else:
                    print(f"  ✗ Could not free port {port}")
                    print(f"     Please manually stop the process using port {port}")
                    return False
        
        print("  ✓ Ports are available")
        return True
    
    def check_prerequisites(self) -> bool:
        """Check if prerequisites are met."""
        print("🔍 Checking prerequisites...")
        
        if not (self.project_root / ".env").exists():
            print("  ⚠️  .env file not found, creating from template...")
            if (self.project_root / ".env.example").exists():
                import shutil
                shutil.copy(self.project_root / ".env.example", self.project_root / ".env")
                print("  ✓ Created .env file")
                print("  ⚠️  Please edit .env with your API keys before running queries")
            else:
                print("  ✗ .env.example not found")
                return False
        
        print("  ✓ Prerequisites check passed")
        return True
    
    def init_data(self) -> bool:
        """Initialize data."""
        print("\n📦 Initializing data...")
        
        db_path = self.project_root / "data" / "chinook.db"
        rag_terms_path = self.project_root / "data" / "jargon_vectors_terms.index"
        
        need_init = False
        
        if not db_path.exists():
            print("  Database not found, will initialize...")
            need_init = True
        
        if not rag_terms_path.exists():
            print("  RAG indexes not found, will initialize...")
            need_init = True
        
        if need_init:
            try:
                result = subprocess.run(
                    [sys.executable, "scripts/init_data.py"],
                    cwd=str(self.project_root),
                    capture_output=True,
                    text=True,
                    timeout=120
                )
                if result.returncode == 0:
                    print("  ✓ Data initialized successfully")
                else:
                    print(f"  ✗ Data initialization failed: {result.stderr}")
                    return False
            except Exception as e:
                print(f"  ✗ Data initialization error: {e}")
                return False
        else:
            print("  ✓ Data already initialized")
        
        return True
    
    def init_rag(self) -> bool:
        """Initialize RAG vector store."""
        print("\n📚 Initializing RAG vector store...")
        
        rag_terms_path = self.project_root / "data" / "jargon_vectors_terms.index"
        
        if rag_terms_path.exists():
            print("  ✓ RAG indexes already exist")
            return True
        
        try:
            result = subprocess.run(
                [sys.executable, "tools/init_vector_store.py"],
                cwd=str(self.project_root),
                capture_output=True,
                text=True,
                timeout=120
            )
            if result.returncode == 0:
                print("  ✓ RAG vector store initialized")
                return True
            else:
                print(f"  ⚠️  RAG initialization warning: {result.stderr[:200]}")
                return True
        except Exception as e:
            print(f"  ⚠️  RAG initialization warning: {e}")
            return True
    
    def start_api(self) -> bool:
        """Start API server."""
        print("\n🚀 Starting API server...")
        
        try:
            self.api_process = subprocess.Popen(
                [
                    sys.executable, "-m", "uvicorn",
                    "api.main:app",
                    "--host", "0.0.0.0",
                    "--port", "8000"
                ],
                cwd=str(self.project_root),
                stdout=None,
                stderr=None,
                text=True
            )
            
            for _ in range(30):
                time.sleep(1)
                try:
                    import requests
                    response = requests.get(f"{self.api_url}/health", timeout=2)
                    if response.status_code == 200:
                        print(f"  ✓ API server started at {self.api_url}")
                        return True
                except Exception:
                    pass
            
            print("  ✗ API server failed to start within 30 seconds")
            return False
            
        except Exception as e:
            print(f"  ✗ Failed to start API server: {e}")
            return False
    
    def start_frontend(self) -> bool:
        """Start frontend server."""
        print("\n🎨 Starting frontend server...")
        
        try:
            self.frontend_process = subprocess.Popen(
                [
                    sys.executable, "-m", "streamlit", "run",
                    "frontend/app.py",
                    "--server.port", "8501",
                    "--server.headless", "true"
                ],
                cwd=str(self.project_root),
                stdout=None,
                stderr=None,
                text=True
            )
            
            for _ in range(30):
                time.sleep(1)
                try:
                    import requests
                    response = requests.get(f"{self.frontend_url}/_stcore/health", timeout=2)
                    if response.status_code == 200:
                        print(f"  ✓ Frontend server started at {self.frontend_url}")
                        return True
                except Exception:
                    pass
            
            print("  ✗ Frontend server failed to start within 30 seconds")
            return False
            
        except Exception as e:
            print(f"  ✗ Failed to start frontend server: {e}")
            return False
    
    def run_demo_query(self) -> bool:
        """Run a demo query to verify the system."""
        print("\n🧪 Running demo query...")
        
        try:
            import requests
            
            test_questions = [
                "查询所有用户的姓名",
                "统计用户总数",
                "查询价格最高的产品"
            ]
            
            for question in test_questions:
                try:
                    response = requests.post(
                        f"{self.api_url}/api/v1/query",
                        json={"question": question},
                        timeout=60
                    )
                    
                    if response.status_code == 200:
                        result = response.json()
                        if result.get("status") == "completed":
                            print(f"  ✓ Query: {question}")
                            print(f"    SQL: {result.get('sql', 'N/A')[:100]}...")
                            return True
                        elif result.get("needs_clarification"):
                            print(f"  ✓ Query needs clarification: {question}")
                            return True
                except Exception as e:
                    print(f"  ⚠️  Query failed: {e}")
                    continue
            
            print("  ⚠️  Demo query verification skipped (API may need API key)")
            return True
            
        except Exception as e:
            print(f"  ⚠️  Demo query error: {e}")
            return True
    
    def show_summary(self):
        """Show demo summary."""
        elapsed_time = time.time() - self.start_time
        
        print("\n" + "=" * 60)
        print("  🎉 NL2SQL Demo Started Successfully!")
        print("=" * 60)
        print()
        print("  📍 Access URLs:")
        print(f"     • Frontend:    {self.frontend_url}")
        print(f"     • API:         {self.api_url}")
        print(f"     • Health:      {self.api_url}/health")
        print(f"     • OpenAPI:     {self.api_url}/openapi.json")
        print()
        print(f"  ⏱️  Startup time: {elapsed_time:.1f} seconds")
        print()
        print("  📝 Quick Test:")
        print("     curl -X POST http://localhost:8000/api/v1/query \\")
        print("       -H 'Content-Type: application/json' \\")
        print("       -d '{\"question\": \"查询所有用户\"}'")
        print()
        print("  ⚠️  Note: Make sure to set your API key in .env file")
        print()
        print("  Press Ctrl+C to stop the demo")
        print("=" * 60)
    
    def open_browser(self):
        """Open browser to frontend."""
        time.sleep(2)
        try:
            webbrowser.open(self.frontend_url)
        except Exception:
            pass
    
    def cleanup(self):
        """Cleanup processes."""
        print("\n🛑 Stopping services...")
        
        if self.frontend_process:
            try:
                self.frontend_process.terminate()
                self.frontend_process.wait(timeout=5)
            except Exception:
                self.frontend_process.kill()
            print("  ✓ Frontend stopped")
        
        if self.api_process:
            try:
                self.api_process.terminate()
                self.api_process.wait(timeout=5)
            except Exception:
                self.api_process.kill()
            print("  ✓ API stopped")
    
    def run(self, open_browser: bool = True) -> bool:
        """Run the complete demo."""
        self.print_banner()
        
        try:
            if not self.check_prerequisites():
                return False
            
            if not self.check_and_free_ports():
                return False
            
            if not self.init_data():
                return False
            
            if not self.init_rag():
                return False
            
            if not self.start_api():
                return False
            
            if not self.start_frontend():
                return False
            
            self.run_demo_query()
            
            if open_browser:
                threading.Thread(target=self.open_browser, daemon=True).start()
            
            self.show_summary()
            
            while True:
                time.sleep(1)
                
                if self.api_process and self.api_process.poll() is not None:
                    print("API process exited unexpectedly")
                    break
                
                if self.frontend_process and self.frontend_process.poll() is not None:
                    print("Frontend process exited unexpectedly")
                    break
            
            return True
            
        except KeyboardInterrupt:
            print("\n\n👋 Demo stopped by user")
            return True
        except Exception as e:
            print(f"\n✗ Demo error: {e}")
            return False
        finally:
            self.cleanup()


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Start NL2SQL Demo")
    parser.add_argument("--no-browser", action="store_true", help="Don't open browser")
    args = parser.parse_args()
    
    demo = NL2SQLDemo()
    success = demo.run(open_browser=not args.no_browser)
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
