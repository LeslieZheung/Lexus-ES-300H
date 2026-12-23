# ES 300h 頂級版｜車庫賞車

用 Blender 以程式建模的 Lexus ES 300h（頂級版、白色車身），放進胡桃木格柵、清水混凝土地板、黑色鐵捲門的室內車庫，再輸出成**一個檔案就能打開**的互動網頁。

![全車](docs/全車.png)

## 直接看

**線上操控：<https://lesliezheung.github.io/Lexus-ES-300H/>**（約 15 MB，第一次開啟要等一下）

也可以下載 [`dist/index.html`](dist/index.html)，用新版 Chrome、Edge 或 Safari 打開。不用安裝，也不用連網路。

| 操作 | 電腦 | 手機 |
|---|---|---|
| 旋轉 | 拖曳、方向鍵 | 單指 |
| 縮放 | 滾輪、`+` `-` | 兩指 |
| 平移 | 右鍵拖曳、Shift＋拖曳 | 兩指拖曳 |
| 靠近看 | 點兩下 | 點兩下 |

上方控制列可以切換外觀與座艙視角、車庫角度與自動巡禮、7 種車色、3 種內裝、車門／行李廂／天窗、車燈、氛圍燈、車庫燈光，也能看規格。

| | |
|---|---|
| ![駕駛座](docs/駕駛座.png) | ![車尾](docs/後斜.png) |
| ![側面](docs/側面.png) | ![低角度](docs/貼地低角.png) |

## 內容

| 路徑 | 說明 |
|---|---|
| `dist/index.html` | 成品網頁 |
| `out/ES300h.blend` | Blender 原始檔（5.3 版） |
| `blender/` | 建模程式：車身曲面、細節、內裝、座椅、車庫、光影烘焙 |
| `textures.py`、`tex/` | 自己畫的貼圖（木紋、混凝土、螢幕、雷雕紋） |
| `web/` | 網頁程式與測試 |

## 重新產生

需要 Blender 5.3、Node.js 22 以上、Python 3（Pillow、NumPy）。Blender 不在預設位置時，用環境變數 `BLENDER` 指定。字型用 Windows 內建的 Bahnschrift 與微軟正黑體。

```bash
./build.sh                       # 建模，存成 out/ES300h.blend
./bake.sh web/data 56            # 烘焙光影（四核心電腦約需十幾分鐘）
python web/prep.py web/data      # 壓縮貼圖
cd web && npm install && npm run build
npm test                         # 冒煙、邊界、角度三種測試，需要本機有 Edge 或 Chrome
```

## 說明與聲明

- 這是**非官方**的個人練習作品，與 Lexus、和泰汽車無關。LEXUS、ES 與相關標誌是其商標所有人的財產。
- 模型依公開的規格數字、官網照片與實車照片手工重建，**不是原廠 CAD**，細部尺寸有推估；不含底盤。
- 儲存庫裡沒有放任何官方或媒體的照片。
- 規格數字取自 Lexus Taiwan 官網，實際配備與售價以官網為準。

參考：[Lexus Taiwan ES](https://www.lexus.com.tw/showroom/ES)、[SuperMoto8](https://www.supermoto8.com/articles/17156)、[工商時報](https://www.ctee.com.tw/news/20260508700027-431207)、[Mobile01](https://www.mobile01.com/topicdetail.php?f=346&t=7253207)
