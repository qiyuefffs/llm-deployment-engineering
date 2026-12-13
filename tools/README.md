# 知识体系阅读版构建

在仓库根目录执行，Python3.10及以上：

```bash
python -m pip install markdown-it-py==4.0.0
python tools/build_deployment_book.py
```

入口是[知识体系目录](../docs/01-deployment-foundations/SUMMARY.md)，构建器按目录读取Markdown，生成[book.html](../docs/01-deployment-foundations/book.html)，保留该文件名兼容已有地址。框架、设备实例、完整技术记录、侧栏、全文搜索和图片嵌在单文件中，下载后可离线检索。带 ▤ 的链接可离线查看 CPU 演练引用的脚本、JSON、日志和指标，其他附件及源文链接仍指向 GitHub。主线阅读保留六部分顺序，全部章节按完整目录翻页。版式与交互分别来自 `reader.css` 和 `reader.js`，生成后仍是单文件。

修改正文后重新构建；不要手工编辑生成的HTML。脚本不连接FlowUs、不下载模型、不上传网站，也不改动独立Case。构建只依赖markdown-it-py及其安装依赖，浏览器端不加载CDN或外部字体。

## 提交前的离线检查

先按上方命令安装依赖并重建中文阅读版。检查中英文目录、相对链接和标题锚点，对比生成文件，再复核公开记录和模拟流式边界。测试不会下载模型。两份 CPU 记录都应保持验收失败，修复脚本后用新目录保留新结果。

```bash
python tools/check_docs.py
python -m unittest discover -s tests -v
python docs/01-deployment-foundations/examples/verify_records.py
```
