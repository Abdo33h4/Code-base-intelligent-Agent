"""Qwen3.5. الافتراضي 9B بـ 4-bit، و4B بـ 4-bit للذاكرة القليلة."""

MODEL_ID = "Qwen/Qwen3.5-9B"
SMALL_MODEL_ID = "Qwen/Qwen3.5-4B"


class QwenGenerator:
    def __init__(self, model_id: str = MODEL_ID, four_bit: bool = True):
        import torch
        from transformers import AutoModelForMultimodalLM, AutoTokenizer, BitsAndBytesConfig
        gpu = torch.cuda.is_available()
        kwargs = {"device_map": {"": 0} if gpu else "cpu",
                  "dtype": torch.float16 if gpu else torch.float32}
        if four_bit:
            kwargs["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=torch.float16)
        self.tokenizer = AutoTokenizer.from_pretrained(model_id)
        self.model = AutoModelForMultimodalLM.from_pretrained(model_id, **kwargs)
        self("Say OK.", max_new_tokens=8)          # warm-up: أول generation كان بطيء

    def __call__(self, prompt: str, max_new_tokens: int = 800) -> str:
        inputs = self.tokenizer.apply_chat_template(
            [{"role": "user", "content": prompt}], add_generation_prompt=True,
            return_dict=True, return_tensors="pt", enable_thinking=False).to(self.model.device)
        output = self.model.generate(**inputs, max_new_tokens=max_new_tokens, do_sample=False)
        new = output[0][inputs["input_ids"].shape[-1]:]
        self.truncated = len(new) >= max_new_tokens      # وصل للحد يعني غالباً اتقطع
        return self.tokenizer.decode(new, skip_special_tokens=True).strip()
