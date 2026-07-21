# Future of Finance
Version 0.26.7.20

Cloud Doing Good 2026 Summer Intern project created by Christopher Chapple and Jack Sagrillo aimed to integrate Oracle NetSuite with Anthropic's Claude to provide financial reports for non profit organizations. Development started 2026/6/9. Christopher Chapple wrote the code while Jack Sagrillo worked on research and alternative paths. Serhii Tymoshenko supervised and advised Christopher

## Project History
The project started out as a way to get Anthropic's Claude to create reproducible and reliable results using a connection to Oracle NetSuite. While using the most advanced model available to us at the time (Fable 5) we saw that AI was consistent at finding the numbers from the database however it often created errors when processing the data, resulting in slight inconsistencies from occurrence to occurrence. On top of this we noticed that a lot of what Claude did was create code and so we wanted to create the code for it in order to add consistency in this manner. Iteration after iteration we moved away from using Claude to a code based approach that implements Claude to add a narrative element to pre calculated data. To stay true to the original intent of this project we will include several prompts to be used with Claude or other relevant LLM models.

## Why Use Python Instead of Claude?
The first key reason is data privacy. LLMs such as Claude are trained to gather data for training purposes, meaning that large amount of user data is being stored in data centers making AI a large data vulnerability. This program gets around that by simply not gathering data. All data taken from NetSuite is stored in RAM and is cleared after each run, only leaving the output in the form of a PDF to show. Information is sent to Claude for analysis but the identity of the user is kept anonymous keeping your organization as some hypothetical entity. Any potential vulnerable or identifiable data never leaves the host machine.

A second concern is computational costs, which at the present is relatively cheap but the potential for change is high, for better or worse. It takes Claude minutes to do what Python can complete in seconds as Claude reconstructs Python code from scratch for each iteration. Writing the Python code for the system cuts down on time, energy, and environmental footprints of these AI systems.

## How This Program Works
The user is greeted with a Graphical User Interface (GUI.py) which allows the user to either enter the settings which allows for connecting the necessary APIs, or to select a report to generate. After collecting necessary information from the user, Python then makes a call to Oracle NetSuite's API and generates the specified report. Once all of the data is collected, Python then makes a call to Claude's API containing a collection of flagged statistics, which Claude then turns into a human readable report and sends back to Python. Finally Python generates a pdf using the ReportLab library and allows the user to download the final copy to their machine for viewing.

![Diagram](./src/Images/CDG%20Summer%20Project%20Diagram.png "Diagram")

While technically Claude can handle many if not all of Python's tasks by itself, it is essentially writing Python code anyway so having the code written beforehand cuts output tokens by significant amounts.

## Setup
Necessary files for the setup process can be found in the setup folder. Important places to note in particular are netSuite.txt which gives required permissions for full functionality, and alias.txt which gives the ability to change the names of tables and variables in the case that your Suite uses different naming conventions from the test case. Please note on the topic of permissions, failing to give proper permissions to SuiteQL will not necessarily fail but may result in silent errors that alter the output's validity. requirements.txt holds all libraries and dependencies

## Miscellaneous Information
### Version Naming Convention
The version is named *.\[Y\]YY.\[M\]M.\[D\]D. The * represents the major release version and the bracketed parts of the date are ignored on zeros (if for some reason this project is kept alive on some corner of the internet past the year 2100)
