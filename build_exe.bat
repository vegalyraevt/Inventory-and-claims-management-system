@echo off
echo Building Inventory Management System executable...

REM Activate virtual environment
call .venv\Scripts\activate.bat

REM Create executable with PyInstaller
pyinstaller --onefile --windowed --name "InventoryManager" ^
    --add-data "README.md;." ^
    --hidden-import=PIL ^
    --hidden-import=PIL._tkinter_finder ^
    --hidden-import=cv2 ^
    --hidden-import=openpyxl ^
    --hidden-import=tkinter ^
    --hidden-import=tkinter.ttk ^
    --hidden-import=tkinter.filedialog ^
    --hidden-import=tkinter.messagebox ^
    inventory_app.py

echo Build complete! Check the 'dist' folder for InventoryManager.exe
pause
