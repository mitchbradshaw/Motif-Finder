MycoWave - the NeurIPS booth demo, take-home copy
=================================================

What this is
------------
The demo from our NeurIPS booth, packed to run on one computer for one person.
It shows 24 hours of electrical signal from living fungi - four recordings,
three species (lion's mane, oyster and a chocolate oyster strain, split gill),
16 electrodes - and walks through how MycoWave finds the "drops" in it: explore
a recording, build a detector, run it everywhere against chance, judge what it
found, browse the library of accepted drops, search every electrode for a shape
you mark or draw, and look at the drops as a population.

Everything runs on this computer. Nothing is sent anywhere, and the demo is
only reachable from this computer (its address starts with 127.0.0.1).


What you need
-------------
- Python 3.10 or newer (from python.org, or Anaconda).
- The first time only, an internet connection - if your Python lacks numpy,
  scipy, fastapi or uvicorn, the starter installs them into a private folder
  inside this one (app/.venv). Your own Python is not changed. This can take a
  few minutes; later starts take a few seconds.
- A web browser (Chrome, Edge, Safari or Firefox).


Start it
--------
Windows: double-click  "Start MycoWave demo (Windows).bat".
         If Windows warns that the file came from the internet, choose
         "Run" (or "More info", then "Run anyway").

Mac:     double-click  "Start MycoWave demo (Mac).command".
         If macOS refuses to open it ("unidentified developer"), use Terminal
         instead: type  bash  and a space, drag the .command file into the
         Terminal window, and press Return.

Any system, from a terminal in this folder:
         python app/start_demo.py
         (add --no-browser to only print the address)

A text window opens; after a few seconds the demo opens in your browser at an
address like http://127.0.0.1:8960/. Keep that window open while you use the
demo. Close it to stop the demo.

Inside the demo, the "Guided tour" button at the bottom of the page walks you
through it; the numbered stops along the top are the same story, one per page.


If something goes wrong
-----------------------
- "Python 3.10 or newer was not found": install Python from
  https://www.python.org/downloads/ (on Windows tick "Add python.exe to PATH"),
  then start again.
- The package install failed: check the internet connection and start again;
  it carries on from where it stopped. To start completely fresh, delete the
  app/.venv folder.
- The browser did not open: copy the address the text window shows into your
  browser.
- "python app/start_demo.py --check" says which Python, packages and data the
  demo would use, without starting it.


What is in this folder
----------------------
app/DATA/neurips_demo   the recordings and everything the booth worked out from
                        them beforehand
app/webui               the demo's web page and its small server
app/Working             one function from the MycoWave research code (the
                        cut that decides which search matches beat chance),
                        copied in so the demo runs without the rest of it
app/BUILD.txt           when and from what this copy was made

To remove the demo, delete this folder (the private environment, if one was
made, is inside it).
