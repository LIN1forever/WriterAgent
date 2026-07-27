ANALYSIS_PROMPT = """你是一个世界观构建的管理者。用户提出了以下世界观需求：

{user_request}

请分析这个需求，决定需要从哪些方面构建世界观。
可选方向：{available_sections}

请返回一个 JSON 格式的分析结果，包含：
1. first_section: 首先构建的方面（从可选方向中选择一个英文key）
2. reasoning: 选择该方向的原因
3. all_needed_sections: 所有需要构建的方面列表（英文key数组）
仅返回 JSON，不要其他内容。"""
