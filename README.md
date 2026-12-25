# 拾光素材库 · Shiguang Media

给 Windows 剪辑师用的本地素材管理工具。按原文件夹浏览，搜索关键词，点击波形试听，选中素材后拖到支持文件拖入的剪辑软件。

![拾光素材库演示界面](preview.png)

## 下载使用（推荐）

Windows 10/11 x64。下载 Releases 里的 `ShiguangMedia-windows.zip`，解压后双击 `ShiguangMedia.exe` 即可，FFmpeg 已打包在内，不需要安装 Python。

## 从源码运行

Python 3.12。先安装 [FFmpeg](https://ffmpeg.org/download.html)，确保 ffmpeg 和 ffprobe 均可在终端中调用。下载本仓库，在解压后的项目目录运行以下 PowerShell 命令。

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
~~~

## 第一次使用

1. 选择「添加目录」，导入自己的音效、音乐和贴纸。首次生成波形需要时间，关闭后可继续扫描。
2. 双击目录逐层浏览，也可以搜索文件名、关键词和自定义标签。自动分类依据文件名、目录、时长和透明通道，可手动修改。
3. 单击音频播放，再次单击暂停。按 Ctrl 多选，拖到剪辑软件的媒体区。不同软件和权限等级可能影响拖放。
4. 左侧右键创建虚拟文件夹。把文件或目录拖到分类上只记录关联。上下拖动左侧目录可调整同级顺序。

## 自定义分类

点左侧「编辑分类规则」会打开数据目录下的 `rules.json`（首次点击自动从内置规则复制一份）。改里面的分类名、关键词和近义词，保存后重启拾光生效。删掉这个文件即恢复默认规则。

## 打包

在 Windows 上运行 `.\build.ps1`，会自动下载 FFmpeg、调用 PyInstaller，产物为 `dist\ShiguangMedia-windows.zip`。推送 `v*` 标签时，GitHub Actions 也会自动构建并发布到 Releases。

## 本地数据

默认使用 Windows 用户目录下的 %LOCALAPPDATA%\ShiguangCommunity 保存索引、缩略图和日志。源文件需保留在原位置。普通搜索离线运行。可选的「本地 AI」会把查询词和分类表发送给本机 Ollama 服务的首个模型，使用前请检查模型配置。仓库不含素材、模型或 FFmpeg 二进制文件。

## 反馈

请在 Issues 写明 Windows 版本、操作步骤、期待效果和实际结果。请先遮挡私人目录、客户素材和账号信息。

## 许可

项目原创代码使用 MIT 许可证，见 [LICENSE](LICENSE)。PySide6、Qt、FFmpeg 等第三方项目按照各自许可提供。

