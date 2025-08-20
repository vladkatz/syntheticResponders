# syntheticResponders
Use Llama 3.3 to simulate US demographically representative agents and answer survey questions

## Project Overview
The objective of this project is to simulate demographically representative agents to answer survey questions, using synthetic data and large language models (LLMs).
The analysis focuses on responses to the American Eagle commercial, aiming to predict whether the backlash it received was predictable based on demographic factors.

## Workflow
Run the files in the following order:

1. **getDemographics.py**
	- Fetches demographic data from the US Census Bureau’s American Community Survey (ACS) 1-year, 2023 via the Census Data API.

2. **assembleRandTable.py**
	- Generates a synthetic population of respondent agents. Specify `N` in the script to set the number of synthetic agents to generate.

3. **questions.txt**
	- Specify the survey questions here. These should correspond to the questions from the provided `economistPoll.pdf`.

4. **promptGen.py**
	- Synthesizes the demographic profiles and the questions into prompts suitable for an LLM.

5. **runLlama.py**
	- Runs the LLM (e.g., Llama) on the generated prompts to simulate agent responses.

6. **postProcess.py**
	- Parses and filters the LLM output, summarizes the results, and exports a table of results for analysis.

## Analysis
The results in `postProcess.csv` are intended to be manually compared to a The Economist/YouGov Poll to assess the predictive power of the synthetic agent approach.
We have used a poll conducted surveying 1635 U.S. Adult citizens conducted August 9 - 11, 2025. The poll was removed from the repo to avoid copyright violations.