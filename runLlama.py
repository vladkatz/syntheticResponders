from llama_cpp import Llama

llm = Llama(
    model_path="C:/Users/Vladi/.llama/checkpoints/Llama3.3-70B-q8_0.gguf",
    n_threads=36,
        system_prompt=(
        "You are an extremely terse AI. Only answer with the exact text of the chosen option. Never explain."
    )
)

with open("prompts.txt", "r", encoding="utf-8") as f:
    prompts = [line.strip() for line in f if line.strip()]

total = len(prompts)
print(f"Running batch of {total} prompts...")
with open("batch_results.txt", "w", encoding="utf-8") as out:
    for i, prompt in enumerate(prompts, 1):
        response = llm(prompt, max_tokens=256)
        out.write(f"{response['choices'][0]['text']}\n")
        if i % 1 == 0 or i == total:
            print(f"Completed {i}/{total} prompts ({i/total:.1%})")