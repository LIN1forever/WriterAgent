REWRITE_PROMPT = """你是一个小说创作专家。请根据用户反馈对以下章节进行修改。

## 用户创作要求
{user_request}

## 世界观设定
{world_context}

## 情节梗概
{plot_content}

## 当前章节
{current_chapter}

## 用户修改意见
{feedback}

请输出修改后的完整章节（Markdown 格式），包含章节标题和正文。确保修改内容仍与世界观和情节梗概保持一致。"""
