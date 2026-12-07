# Contributing

欢迎 issue / PR。

## 开发流程

1. 修改 `SKILL.md` 或 `references/`。
2. 运行 `python scripts/validate_skill.py`，确保通过。
3. 更新 `CHANGELOG.md`（用户可见的变化）。
4. 提交 PR，说明改动目的、验证方式和目标平台。

## 约定

- 命令要能在 **Windows PowerShell 5.1** 直接执行；新增命令请在 PR 里附实测输出。
- 不提交 token、`.env`、`work/*-token.txt`、个人绝对路径；示例路径请标注“示例”。
- 中文为主，命令/路径/平台名保留英文。
- 发布相关改动必须同时更新回滚说明。
- 引用外部资料时给出链接；不要拷贝受版权保护的素材。

## License

贡献即同意以 [MIT](LICENSE) 许可发布。
