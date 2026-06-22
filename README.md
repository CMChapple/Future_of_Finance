# Future of Finance
Version 0.26.6.19

Cloud Doing Good 2026 Summer Intern project created by Christopher Chapple and Jack Sagrillo aimed to integrate Oracle NetSuite with Anthropic's Claude to provide financial reports for non profit organizations. Development started 2026/6/9. Christopher Chapple wrote the code while Jack Sagrillo worked on research and alternative paths. Serhii Tymoshenko supervised and advised Christopher

## Project History
The project started out as a way to get Anthropic's Claude to create reproducable and reliable results using a connection to Oracle NetSuite. While using the most advanced model available to us at the time (Fable 5) we saw that AI was consistent at finding the numbers from the database however it often created errors when processing the data, resulting in slight inconsistencies from occurence to occurence. On top of this we noticed that a lot of what Claude did was create code and so we wanted to create the code for it in order to add consistency in this manner. Iteration after iteration we moved away from using Claude to a code based approach that implements Claude to add a narrative element to pre calculated data. To stay true to the original intent of this project we will include several prompts to be used with Claude or other relevant LLM models.

## Warning for Sensitive Data
This program uses Antrhopic's Claude to process data into human readable reports. Large Language Models (LLMS) such as Claude are trained to remember and store data to increase capabilities which makes them vulnerable to data breaches. While this program is only designed to send basic identifying information and statistics, it is important to take sanitization measures for sensitive data.

## How This Program Works
The user is greeted with a Graphical User Interface (GUI.py) which allows the user to either enter the settings which allows for connecting the necessary APIs, or to select a report to generate. After collecting necessary information from the user, Python then makes a call to Oracle NetSuite's API and generates the specified report. Once all of the data is collected, Python then makes a call to Claude's API containing a collection of flagged statistics, which Claude then turns into a human readable report and sends back to Python. Finally Python generates a pdf using the ReportLab library and allows the user to download the final copy to their machine for veiwing.

![Diagram](./src/Images/CDG%20Summer%20Project%20Diagram.png "Diagram")

While techincally Claude can handle many if not all of Python's tasks by itself, it is essentially writing Python code anyway so having the code written beforehand cuts output tokens by significant amounts.

## Miscilanious Information
### Version Naming Convention
The version is named *.\[Y\]YY.\[M\]M.\[D\]D. The * represents the major release version and the bracketed parts of the date are ommited on zeros (if for some reason this project is kept alive on some corner of the internet past the year 2100)

# Prompts
May be moved to its own MD file closer to launch. These prompts are the original product of this project. Jack continued to develop these to allow for users to maintain the conversational nature of Claude which is otherwise lost through the API. We as a development team do not take accountability for any innacuracies produced by 