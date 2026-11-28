# 第三方绘图 Skills

五个可选后端通过 Git 子模块安装。主仓库记录上游 URL 和已选定的提交，各后端的代码和许可证随子模块获取。

## 安装

在 `ai-infra-visual` 根目录运行：

```bash
git submodule update --init --recursive
```

也可以按需下载单个后端，例如 `git submodule update --init -- third_party/skills/drawio-skill`。

## 实际 SKILL.md 入口

| 后端 | 相对于 `ai-infra-visual` 的技能入口 |
| --- | --- |
| academic-diagram | `third_party/skills/academic-diagram-skill/SKILL.md` |
| ML Architecture Diagram | `third_party/skills/ml-architecture-diagram-skill/SKILL.md` |
| drawio-skill | `third_party/skills/drawio-skill/skills/drawio-skill/SKILL.md` |
| visual-explainer | `third_party/skills/visual-explainer/plugins/visual-explainer/SKILL.md` |
| PaperBanana | `third_party/skills/paperbanana/skill/SKILL.md` |

这些路径已在 `registry.json` 登记，可运行：

```bash
python scripts/check_backends.py
```

查看缺失和可用后端。仅检查本地文件，不会执行上游脚本或联网安装依赖。

## 更新固定版本

当项目维护者要更新某个后端时，先检查上游变更并验证所需功能，然后在主仓库提交新的子模块引用。以 `drawio-skill` 为例：

```bash
git submodule update --init --remote -- third_party/skills/drawio-skill
git add -- third_party/skills/drawio-skill
git commit -m "Update drawio-skill submodule"
```

## 注意：存放不等于自动注册

这些仓库存放在 `ai-infra-visual/third_party/skills/` 后，**可被总控按 registry 定位并读取**。Cursor 官方文档说明其在 Skills 根目录下递归发现 `SKILL.md`；实际是否呈现为可直接调用的独立 Skill 需要在 Cursor 当前版本中检查。其他宿主（如 Codex）发现机制可能不同。

- 通过 `ai-infra-visual` 使用时：总控 Skill 按 registry 查找并阅读目标 `SKILL.md`，检查依赖后调用相应脚本或按照指令绘制；不假定第三方 Skill 本身就是可执行 API。
- 如果当前宿主未发现，或希望在别的项目复用某个第三方 Skill，再将真正的 Skill 目录复制/链接到宿主的 Skills 根目录，保留相对资源结构；**不要在已自动发现时重复注册**，以免名称冲突。注意完整 Git 仓库还可能包含多个嵌套 `SKILL.md`，应在安装后检查实际发现列表。
- PaperBanana 来源为作者维护的 `dwzhu-pku/PaperBanana`，不是另一份 Google Research 仓库；可能要求 API key/额外 Python 依赖。请阅读上游 `skill/SKILL.md` 后再运行。
- 五个仓库各有开源许可证和第三方依赖；不要将其源码自动打入本 Skill 发布包或把有许可限制的参考图片直接再发布。

`registry.json` 是本地目录映射，不是联网 API 配置。不要在其中填写密钥。
