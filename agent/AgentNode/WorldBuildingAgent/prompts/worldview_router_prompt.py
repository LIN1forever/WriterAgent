ROUTER_PROMPT = """用户需求：{user_request}

已完成的方向：{completed}
剩余待完成的方向：{remaining}

请根据已完成的上下文，选择下一个最合理的方向来构建。
仅返回一个英文 key，不要其他内容。"""
