# FableForge

[English](README.md) | [中文](README_zh.md)

**FableForge** 是一个由 AI 驱动的文字冒险 D&D 引擎，利用 Google 的 Gemini 模型作为无限的地下城主 (DM)。它具有带有实时叙事流的图形用户界面 (GUI)，自动为场景生成 AI 图像，以及动态的游戏状态跟踪。

![DungeonGemini GUI](GUI.png)

## 功能特点

*   **AI 地下城主**: 由 Google Gemini 1.5 Pro 提供支持，提供无限的故事叙述、NPC 互动和战斗场景。
*   **视觉效果**: 自动 AI 图像生成（使用 Gemini Imagen 3）为每个场景创建大气的背景插图。
*   **图形界面**: 使用 Tkinter 构建的简洁、暗色主题的图形界面。
    *   **故事窗口**: 在大气的背景上显示带有流式文本的叙事。
    *   **游戏状态面板**: 实时跟踪位置、玩家、库存和世界状态。
*   **动态世界**: AI 跟踪时间、地点和 NPC，保持一致的世界状态。
*   **存档/读档系统**: 完整的战役存档和读档功能。

## 前置要求

*   Python 3.8+
*   已启用 Gemini API 的 Google Cloud 项目。
*   Google Gemini 的 API 密钥。

## 安装

1.  **克隆仓库**:
    ```bash
    git clone https://github.com/yourusername/FableForge.git
    cd FableForge
    ```

2.  **安装依赖**:
    ```bash
    pip install -r requirements.txt
    ```

3.  **配置环境**:
    *   打开 `config/.env` (或基于它创建一个)。
    *   添加你的 Google API 密钥:
        ```env
        GOOGLE_API_KEY=your_api_key_here
        ```
    *   (可选) 调整其他设置，如 `IMAGE_MODEL` 或 `IMAGE_STYLE`。

## 使用方法

运行主脚本开始游戏:

```bash
python src/main.py
```

### 游戏玩法

*   **新游戏**: 选择一个战役设定（例如，“哥布林埋伏”）并创建你的角色。
*   **加载游戏**: 恢复之前的冒险。
*   **互动**: 在输入框中输入你的行动。你可以做任何你想做的事——战斗、交谈、探索或使用魔法。AI DM 会做出相应的回应。
*   **图像**: 游戏会自动为新地点和战斗遭遇生成插图。你可以使用“隐藏/显示图像”按钮切换图像的可见性。

## 目录结构

*   `src/`: 游戏引擎、GUI 和 AI 客户端的源代码。
*   `config/`: 配置文件、提示词和战役定义。
*   `saves/`: 存档数据和生成的图像。
*   `tests/`: 单元测试。

## 许可证

[MIT License](LICENSE)
