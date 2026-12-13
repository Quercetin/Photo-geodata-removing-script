# Photo-geodata-removing-script
Vibe coding Chat GPT 6.2 Sol. 
Python script removes geodata from photos on both Windows and linux, tested on Windows 11
PHOTO GEO CLEANER
How to check and remove geolocation metadata from photos

GET STARTED

Put photo_geo_cleaner.py in the same folder as your photos. The script
processes JPEG, HEIC/HEIF, PNG, WebP, and AVIF files directly in that
folder. It skips nested folders.

WINDOWS 11

1. Open Command Prompt (cmd) and check your Python version:

   py -3 --version

   You need Python 3.9 or later. If the py command is unavailable, try
   python --version and use python in place of py -3 below. If needed,
   download Python from https://www.python.org/downloads/windows/

2. Download the Windows ExifTool ZIP from https://exiftool.org/ and
   extract it. For a 64-bit Windows PC, use the 64-bit package. Place
   exiftool(-k).exe and the entire exiftool_files folder alongside
   photo_geo_cleaner.py. Rename exiftool(-k).exe to exiftool.exe. The
   (-k) filename makes ExifTool pause for keyboard input. If Windows
   hides file extensions, first enable View > Show > File name
   extensions in File Explorer.

3. Open the photo folder in File Explorer. Type cmd in the address bar
   and press Enter. In the Command Prompt window, run:

   py -3 photo_geo_cleaner.py

   If you use the python command instead, run:

   python photo_geo_cleaner.py

LINUX (UBUNTU 24.04 OR DEBIAN)

1. Open a terminal and install Python and ExifTool:

   sudo apt update
   sudo apt install python3 libimage-exiftool-perl

2. Change to your photo folder and run the script. In this example,
   the folder is called Photos and is in your home directory. Replace
   the path with the location of your own folder.

   cd "$HOME/Photos"
   python3 photo_geo_cleaner.py

FIND YOUR RESULTS

- The cleaned_photos subfolder contains the copies in their original
  format and resolution. Photos with no recognized geotags are copied
  as well. The original files stay in the source folder.
- Open geolocation_report.json inside the output folder with any text
  editor. The report lists each file, detected geolocation values,
  and the result. The script writes report field names and status
  messages in Ukrainian.
- The report contains the original coordinates and location details
  when available. Share only the cleaned photos if you want to keep
  that information private.
- If a file is marked "помилка" (error), check "причина" (reason) in the
  report. The script skips publishing a cleaned copy for that file.
- Running the script again creates a new subfolder, for example
  cleaned_photos_002.
