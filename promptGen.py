import csv

INPUT_CSV = 'synthetic_people.csv'
OUTPUT_TXT = 'prompts.txt'


def generate_prompt(row, question):
	return (f"Imagine you are a {row['age']}-year-old {row['sex']} who is {row['race_ethnicity']}, "
			f"has completed {row['education']}, and has a household income of ${row['household_income']}. "
			f"{question}")


def main():
	# Read questions
	with open('questions.txt', encoding='utf-8') as qf:
		questions = [line.strip() for line in qf if line.strip()]

	# Read people
	with open(INPUT_CSV, newline='', encoding='utf-8') as csvfile:
		reader = list(csv.DictReader(csvfile))

	# Multiply each row by number of questions and append question
	prompts = []
	for row in reader:
		for question in questions:
			prompts.append(generate_prompt(row, question))

	with open(OUTPUT_TXT, 'w', encoding='utf-8') as f:
		for prompt in prompts:
			f.write(prompt + '\n')

if __name__ == '__main__':
	main()