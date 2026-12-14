# 國泰平實 21F A3｜RTX 4070（12GB）本地 AI 寫實室內渲染套件

本資料夾已為您準備好 **無 UI、精準 5.0m 寬 A3 官方傢配圖比例、含 100% 真實 21F 空拍窗景** 的 4 張 3D 底圖（`base_views/`），解析度皆為最適合 RTX 4070 12GB VRAM 一次生成的 **`1344 × 768`（16:9）**。

---

## 一、快速流程（4070 生圖 → Mac 瀏覽）

1. **將整個 `comfyui_kit` 資料夾複製到您的 RTX 4070 電腦**（或透過區域網路共享）。
2. 在 4070 電腦開啟 **WebUI Forge（最簡單）** 或 **ComfyUI**，使用下方推薦參數與 Prompt 進行 **圖生圖（img2img）＋ ControlNet（鎖定格局與窗外實景）**。
3. 將生好的高畫質圖片複製回 Mac 的：
   ```
   /Users/ericchen/app/cathay-pingshi-21f-a3/renders/
   ```
   覆蓋對應檔名（`living_scheme_A.jpg`、`living_scheme_B.jpg`、`living_scheme_C.jpg`、`master_bedroom.jpg`、`balcony_day.jpg`）。
4. 在 Mac 瀏覽器重新整理 **http://127.0.0.1:8765/** → 點右上角 **「🖼️ 擬真渲染圖 (6張)」** 即可全螢幕對比欣賞！

---

## 二、RTX 4070（12GB）最佳模型與參數（最穩定、一張約 15～30 秒）

### 推薦方案 A：SDXL + ControlNet（最推薦！鎖定 3D 格局與窗景最精準）
* **主模型（Checkpoint）**：`Juggernaut XL v9 / XI` 或 `RealVisXL V4.0 / V5.0`（建築室內攝影最強）
* **操作頁籤**：`img2img`（或 `Inpaint` 塗抹室內、**保留窗戶外面的真實 21F 空拍景色不重繪**！）
* **解析度**：`1344 × 768`（與底圖相同）
* **Sampling / Steps**：`DPM++ 2M Karras` / `28–32 steps`
* **CFG Scale**：`5.5 – 6.5`
* **Denoising Strength（重繪幅度）**：
  * **純 img2img**：`0.55 – 0.65`（越高室內越寫實，但超過 0.72 窗外可能會變形）
  * **用 Inpaint 只重繪室內（強烈推薦！）**：把窗戶玻璃以外的室內塗黑重繪，`Denoising = 0.72 – 0.78`，這樣 **室內會達到雜誌實拍等級，窗外 100% 維持原版 21F 真實空拍照片一像素不變！**
* **ControlNet 設定（開 2 個效果極佳）**：
  * **Unit 0**：`Depth`（Preprocessor: `depth_anything_v2` 或 `depth_midas`，Weight: `0.65`，End: `0.85`）
  * **Unit 1**：`Canny`（Preprocessor: `canny`，Weight: `0.45`，End: `0.75`）

### 推薦方案 B：Flux.1 Dev FP8 / GGUF Q6_K（12GB VRAM 可跑，材質光影更頂級）
* 若您在 4070 上用 **ComfyUI / Forge 跑 Flux.1-dev-fp8**：
  * Steps: `24`，Guidance: `3.5`，Denoising: `0.58`（或搭配 Inpaint 保留窗外原圖）。
  * 直接沿用下方同樣的英文 Prompt 即可。

---

## 三、各空間專屬 Prompt（直接複製貼上）

### 1. 客廳・方案 A（現代淺灰白橡）— 底圖：`base_views/01_living_base.png`
**Positive Prompt:**
> photorealistic architectural interior photography of a luxury modern Taiwanese high-rise apartment living room, 80x80cm light cool-grey matte porcelain floor tiles, bookmatched white-grey veined Italian marble TV feature wall with warm vertical walnut wood slats and hidden LED backlit glow, floating walnut media console, 75-inch slim TV, plush light-grey curved fabric sectional sofa on a large round woven rug, oval white marble coffee table and smoked-glass brass side table, pleated floor-to-ceiling sheer white and grey curtains framing dark-bronze YKK aluminum sliding glass doors, recessed ceiling with warm indirect cove lighting, bright natural southern daylight, Architectural Digest style, shot on 24mm tilt-shift lens, ultra-detailed, 8k, realistic global illumination

**Negative Prompt (SDXL用):**
> cartoon, 3d render, cgi, sketch, blurry, distorted windows, deformed furniture, oversaturated, watermark, text, low quality

---

### 2. 客廳・方案 B（沉穩深灰銀柚輕奢）— 底圖：`base_views/01_living_base.png`
**Positive Prompt:**
> photorealistic architectural interior photography of a refined contemporary luxury Taiwanese high-rise apartment living room, 80x80cm medium charcoal-grey matte porcelain floor tiles, dramatic dark grey veined marble TV feature wall with dark walnut vertical fluted wood slats and warm champagne-gold backlit LED strips, plush dark-grey bouclé curved sectional sofa on a large round textured rug, dark marble and brass nesting coffee tables, pleated charcoal drapes and white sheer curtains framing dark-bronze YKK sliding glass doors, warm ambient recessed cove ceiling lighting, natural afternoon daylight, Architectural Digest photography, 24mm lens, ultra-realistic, 8k

---

### 3. 客廳・方案 C（溫潤暖米淺橡日系奶油風）— 底圖：`base_views/01_living_base.png`
**Positive Prompt:**
> photorealistic architectural interior photography of a warm modern Japandi Taiwanese high-rise apartment living room, 80x80cm warm cream-beige matte porcelain floor tiles, warm travertine stone TV feature wall with light natural oak vertical fluted wood slats and soft warm backlit LED glow, creamy off-white linen curved sectional sofa on a large round wool rug, travertine oval coffee table, light oak floating console, pleated beige linen drapes and sheer white curtains framing dark-bronze YKK sliding glass doors, soft warm natural sunlight, editorial interior design photography, 24mm lens, ultra-realistic, 8k

---

### 4. 餐廳→客廳大景（含雙環吊燈與玻璃酒櫃）— 底圖：`base_views/02_dining_living_base.png`
**Positive Prompt:**
> photorealistic wide-angle architectural interior photography looking from a modern luxury dining room into a sunlit south-facing living room, 6-seat white veined marble dining table with curved upholstered designer dining chairs, sculptural double-ring brushed brass warm LED chandelier overhead, built-in smoked-glass illuminated wine and display cabinet on the right, matte-black framed fluted glass sliding door to a modern LEICHT kitchen, light-grey 80x80cm matte porcelain tile flooring, bright natural daylight from floor-to-ceiling balcony glass doors, Architectural Digest photography, 24mm lens, ultra-detailed, 8k

---

### 5. 主臥室（無陽台・東側軟包床頭・南向真實窗景）— 底圖：`base_views/03_master_base.png`
**Positive Prompt:**
> photorealistic architectural interior photography of a boutique hotel-style master bedroom in a luxury Taiwanese high-rise apartment, Kronotex light white-oak engineered wood plank flooring, wide floor-to-ceiling dark-bronze YKK aluminum window with pleated sheer white curtains (NO balcony outside the window), plush king-size bed with neutral linen bedding, vertical channel-tufted upholstered headboard and warm oak fluted wall with hidden LED lighting, warm natural southern sunlight streaming across the oak floor, calm luxury residential design, 24mm lens, ultra-realistic, 8k

---

### 6. 21F 景觀陽台（鎖定真實 21F 空拍視野）— 底圖：`base_views/04_balcony_base.png`
*(建議用 Inpaint 只重繪前景的陽台地磚、玻璃欄杆、戶外休閒椅與橄欖樹，完全保留窗外空拍風景！)*
**Positive Prompt:**
> photorealistic architectural photography standing on a luxury 21st-floor high-rise apartment balcony, 15x75cm warm grey wood-look porcelain tile flooring, dark-grey and warm-wood aluminum slat ceiling, crystal clear laminated glass balustrade with slim dark-bronze handrail, two modern minimalist outdoor lounge chairs with linen cushions and a potted olive tree, crisp natural daylight, 24mm lens, ultra-realistic, 8k
