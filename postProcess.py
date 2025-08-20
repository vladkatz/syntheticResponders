import collections


def clean_and_extract_blocks(input_file, output_file):
	with open(input_file, encoding='utf-8') as f:
		raw_lines = [line.rstrip('\n') for line in f]
	blocks = []
	current = []
	# Possible Q1 answers
	q1_answers = [
		"Generally headed in the right direction",
		"Off on the wrong track",
		"Not sure"
	]
	def strip_prefix(line):
		for p in ("1. ", "2. ", "3. "):
			if line.startswith(p):
				return line[len(p):]
		return line
	for line in raw_lines:
		if line.strip() == '':
			if len(current) == 3:
				# Remove prefixes
				cleaned = [strip_prefix(l) for l in current]
				# Only keep block if first line is a valid Q1 answer
				if any(cleaned[0].startswith(ans) for ans in q1_answers):
					blocks.append(cleaned)
			current = []
		else:
			current.append(line.strip())
	if len(current) == 3:
		cleaned = [strip_prefix(l) for l in current]
		if any(cleaned[0].startswith(ans) for ans in q1_answers):
			blocks.append(cleaned)
	# Write cleaned blocks to output file
	with open(output_file, 'w', encoding='utf-8') as out:
		for block in blocks:
			for l in block:
				out.write(l + '\n')
			out.write('\n')
	# Flatten blocks for further processing
	return [l for block in blocks for l in block]

def summarize_responses_from_lines(lines, question_exprs):
	results = []
	idx = 0
	for q, exprs in enumerate(question_exprs, 1):
		count = collections.Counter()
		for _ in range(len(lines)//len(question_exprs)):
			if idx >= len(lines):
				break
			for expr in exprs:
				if expr in lines[idx]:
					count[expr] += 1
					break
			idx += 1
		total = sum(count.values())
		summary = {k: (v, v/total*100 if total else 0) for k, v in count.items()}
		results.append((q, summary))
	return results


def print_summary(results, question_texts):
	for i, summary in results:
		print(f"\nQuestion {i}: {question_texts[i-1]}")
		for expr, (count, pct) in summary.items():
			print(f"  {expr}: {count} ({pct:.2f}%)")

def save_summary_csv(results, question_texts, filename):
	import csv
	with open(filename, 'w', newline='', encoding='utf-8') as f:
		writer = csv.writer(f, delimiter=',')
		for i, summary in results:
			# Remove illegal characters from question text
			qtext = question_texts[i-1].replace('\n', ' ').replace('\r', ' ').replace(':', '').replace('?', '')
			writer.writerow([f"Question {i}: {qtext}"])
			total = sum(count for count, _ in summary.values())
			pct_total = sum(pct for _, pct in summary.values())
			for expr, (count, pct) in summary.items():
				expr_clean = expr.replace(':', '').replace('\n', ' ').replace('\r', ' ')
				writer.writerow([f"  {expr_clean}", count, f"{pct:.2f}%"])
			writer.writerow(["Total:", total, f"{pct_total:.2f}%"])
			writer.writerow([])

if __name__ == "__main__":
	# Define expressions for each question
	question_exprs = [
		["Generally headed in the right direction", "Off on the wrong track", "Not sure"],
		["Excellent", "Good", "Fair", "Poor", "Don’t know"],
		["Clever", "Offensive", "Neither", "Not sure"],
	]
	question_texts = [
		"Would you say things in this country today are...",
		"How would you describe the current state of the American economy?",
		"Would you think the advertisement is more...?",
	]
	cleaned_lines = clean_and_extract_blocks("batch_results.txt", "filtered_results.txt")
	results = summarize_responses_from_lines(cleaned_lines, question_exprs)
	print_summary(results, question_texts)
	save_summary_csv(results, question_texts, "postProcess.csv")
