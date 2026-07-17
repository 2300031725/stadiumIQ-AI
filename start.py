import os
import sys
import subprocess
import threading
import time

def log_output(stream, prefix):
    # Determine default system console encoding
    encoding = sys.stdout.encoding or 'utf-8'
    try:
        for line in iter(stream.readline, b''):
            decoded = line.decode('utf-8', errors='replace').rstrip()
            if decoded:
                # Safely encode/decode to replace characters not supported by the console
                safe_str = decoded.encode(encoding, errors='replace').decode(encoding)
                print(f"{prefix} {safe_str}", flush=True)
    except Exception as e:
        print(f"{prefix} Error reading log: {e}", flush=True)

def main():
    # Enable ANSI escape color sequences on Windows
    if os.name == 'nt':
        os.system('')

    root_dir = os.path.dirname(os.path.abspath(__file__))
    backend_dir = os.path.join(root_dir, 'backend')
    frontend_dir = os.path.join(root_dir, 'frontend')

    print("=" * 60, flush=True)
    print(" StadiumIQ AI - Parallel Dev Server Runner", flush=True)
    print("=" * 60, flush=True)
    print("Starting backend and frontend services in parallel...", flush=True)

    # Start Backend
    print("[System] Launching FastAPI backend...", flush=True)
    backend_cmd = [sys.executable, '-m', 'uvicorn', 'app.main:app', '--reload']
    backend_proc = subprocess.Popen(
        backend_cmd,
        cwd=backend_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        stdin=subprocess.PIPE
    )

    # Start Frontend
    print("[System] Launching React/Vite frontend...", flush=True)
    npm_cmd = 'npm.cmd' if os.name == 'nt' else 'npm'
    frontend_cmd = [npm_cmd, 'run', 'dev']
    frontend_proc = subprocess.Popen(
        frontend_cmd,
        cwd=frontend_dir,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        stdin=subprocess.PIPE
    )

    # Threads for non-blocking I/O log reading
    backend_thread = threading.Thread(target=log_output, args=(backend_proc.stdout, "\033[94m[Backend]\033[0m"))
    frontend_thread = threading.Thread(target=log_output, args=(frontend_proc.stdout, "\033[92m[Frontend]\033[0m"))

    backend_thread.daemon = True
    frontend_thread.daemon = True

    backend_thread.start()
    frontend_thread.start()

    print("[System] Both services started successfully.", flush=True)
    print("         Backend API: http://localhost:8000", flush=True)
    print("         Frontend UI: http://localhost:5173", flush=True)
    print("Press Ctrl+C to stop both services.", flush=True)
    print("-" * 60, flush=True)

    try:
        while True:
            # Check if processes are alive
            b_code = backend_proc.poll()
            f_code = frontend_proc.poll()

            if b_code is not None:
                print(f"\n[System] Backend process exited with code {b_code}.", flush=True)
                break
            if f_code is not None:
                print(f"\n[System] Frontend process exited with code {f_code}.", flush=True)
                break
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n[System] Ctrl+C received. Shutting down...", flush=True)
    finally:
        # Graceful shutdown
        for name, proc in [("Frontend", frontend_proc), ("Backend", backend_proc)]:
            if proc.poll() is None:
                print(f"[System] Terminating {name}...", flush=True)
                try:
                    proc.terminate()
                    proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    print(f"[System] Killing {name} forcefully...", flush=True)
                    proc.kill()
        print("[System] Clean exit completed.", flush=True)

if __name__ == '__main__':
    main()
