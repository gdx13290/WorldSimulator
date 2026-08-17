# WorldSimulator v14.1 — 程序化世界地图 + GitHub Actions Windows 构建

## 这版的核心变化

- 地图本体由 Seed + 程序化噪声生成，不依赖 AI 背景图。
- 地形包含海洋、浅海、海岸、平原、森林、荒漠、高原、山脉、雪山、湿地、苔原。
- 根据高程生成河流路径。
- 国家疆域按势力中心与可居住陆地网格生成。
- 城市、村镇、遗迹、港口、关隘、圣地和资源点根据地形条件生成。
- 相同 Seed + 相同地图尺寸可以复现相同世界结构。
- 保留人物、随机概率事件、时间流速、回档、魄风暴、图层和导演模式基础功能。

## Windows 本地构建

在 Windows 安装 Python 3.12 后，双击 `build.bat`。

输出：

`dist\\WorldSimulator\\WorldSimulator.exe`

单文件版本：

`build_onefile.bat`

输出：

`dist\\WorldSimulator.exe`

## GitHub Actions 构建

1. 在 GitHub 新建一个仓库。
2. 把本目录所有内容上传到仓库根目录。
3. 进入 `Actions` → `Build Windows EXE`。
4. 点击 `Run workflow`。
5. 默认生成文件夹版；勾选 `onefile` 则生成单文件版。
6. Workflow 完成后，在该运行记录的 `Artifacts` 中下载 ZIP。

GitHub-hosted Windows runner 会执行真正的 Windows 打包；`setup-python` 用于配置固定 Python 版本，构建产物通过 Actions artifact 上传。参见 GitHub 官方 Actions 文档。 

## 地图说明

AI 图片不再承担地图地形本体。AI 图片只用于城市/资源/人物等视觉贴纸；海陆、地形、河流、国家疆域由程序运行时生成。
