import tkinter as tk
import sys
import time

def show_alert(title="SECURITY ALERT", message="UNAUTHORIZED ACCESS DETECTED"):
    """
    Displays a fullscreen, blinking red alert window.
    Designed to "scare" or immediately notify the local user of a breach.
    """
    try:
        root = tk.Tk()
        root.title(title)
        
        # Fullscreen and stay on top
        root.attributes('-fullscreen', True)
        root.attributes('-topmost', True)
        root.configure(background='black')
        
        # Allow exit via Escape
        root.bind("<Escape>", lambda e: root.destroy())
        
        # Frame for centering
        frame = tk.Frame(root, bg='black')
        frame.pack(expand=True)

        # Large Warning Icon/Text
        lbl_title = tk.Label(
            frame, 
            text="⚠️ SYSTEM COMPROMISED ⚠️" if "Hacked" in message else "⚠️ SECURITY ALERT ⚠️",
            font=("Courier", 48, "bold"), 
            fg="red", 
            bg="black"
        )
        lbl_title.pack(pady=20)

        lbl_msg = tk.Label(
            frame, 
            text=message, 
            font=("Courier", 24, "bold"), 
            fg="white", 
            bg="black",
            wraplength=root.winfo_screenwidth() - 100
        )
        lbl_msg.pack(pady=20)
        
        lbl_footer = tk.Label(
            frame, 
            text="Administrator has been notified.
System lockdown initiated.",
            font=("Courier", 18), 
            fg="yellow", 
            bg="black"
        )
        lbl_footer.pack(pady=40)

        # Flashing effect
        def flash():
            current_bg = root.cget("bg")
            new_bg = "red" if current_bg == "black" else "black"
            new_fg = "white" if new_bg == "red" else "red"
            
            root.configure(background=new_bg)
            frame.configure(background=new_bg)
            lbl_title.configure(background=new_bg, fg=new_fg)
            lbl_msg.configure(background=new_bg)
            lbl_footer.configure(background=new_bg)
            
            root.after(500, flash)

        # Start flashing
        flash()
        
        # Auto-close after 15 seconds to prevent permanent lockout of legitimate user
        root.after(15000, root.destroy)
        
        root.mainloop()
        return True
        
    except Exception as e:
        # Fallback for headless systems
        print(f"!!! CRITICAL VISUAL ALERT FAILED: {e} !!!", file=sys.stderr)
        print(f"!!! MESSAGE: {message} !!!", file=sys.stderr)
        return False

if __name__ == "__main__":
    msg = sys.argv[1] if len(sys.argv) > 1 else "You are now Hacked"
    show_alert(message=msg)
