import subprocess
import time
import os

def run_gui_and_screenshot():
    print("Starting YTDLP GUI application on DISPLAY :0...")
    
    # Start the process in the background
    env = os.environ.copy()
    env["DISPLAY"] = ":0"
    
    # We run using the virtual env python interpreter
    process = subprocess.Popen(
        ["./venv/bin/python", "main.py"],
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )
    
    # Wait for the window to render (3 seconds)
    print("Waiting 5 seconds for application to render...")
    time.sleep(5)
    
    # Take screenshot using 'import' utility from ImageMagick
    screenshot_path = "/home/vini/.gemini/antigravity/brain/62831a52-6624-458d-9d8c-36ec68613338/app_screenshot.png"
    print(f"Taking screenshot and saving to {screenshot_path}...")
    try:
        subprocess.run(["spectacle", "-b", "-n", "-o", screenshot_path], env=env, check=True)
        print("Screenshot captured successfully!")
    except Exception as e:
        print(f"Failed to capture screenshot with spectacle: {e}")
        print("Trying fallback using import command...")
        try:
            subprocess.run(["import", "-window", "root", screenshot_path], env=env, check=True)
            print("Fallback screenshot captured successfully!")
        except Exception as e2:
            print(f"Fallback failed: {e2}")
        
    # Terminate the application
    print("Terminating GUI application...")
    process.terminate()
    try:
        stdout, stderr = process.communicate(timeout=3)
        print("\n--- Application Standard Output ---")
        print(stdout)
        print("--- Application Standard Error ---")
        print(stderr)
    except subprocess.TimeoutExpired:
        print("Process did not terminate in time. Killing it...")
        process.kill()
        stdout, stderr = process.communicate()
        print("\n--- Application Standard Output (Killed) ---")
        print(stdout)
        print("--- Application Standard Error (Killed) ---")
        print(stderr)

if __name__ == "__main__":
    run_gui_and_screenshot()
