# 方案八深度環景

從專案根目錄以 localhost:8765 提供靜態檔案。產生工具使用 Chrome、playwright-core、Python 3、OpenCV、SciPy、NumPy 與 Pillow。使用獨立 Chrome 執行個體，不需要變更原本的即時漫遊。

1. 執行 `node tools/walk8/capture.cjs map`。工具在記憶體內插入取景函式，載入方案八、餐桌全收、4070 的 4K 烘焙貼圖。將膝下至頭部範圍的幾何投影至平面。
2. 執行 `python3 tools/walk8/plan.py`。檢查 check.png，確認 560 個位置避開櫃體和隔間。座標以公尺為單位，視高 1.62 公尺。
3. 執行 `node tools/walk8/capture.cjs`，可指定視點編號。工具略過已存在的影像組。若重新取景，先把舊的 views、quick 目錄移到備份位置，再建立空目錄，避免混用新舊座標。
4. 執行 `python3 tools/walk8/verify.py` 產生移動用預覽圖並檢查影像尺寸、重複和最近深度。將 mask.png 複製為 walk8/plan.png。
5. 在 /walk8/ 測試平面圖、碰撞、切換房間和雙眼視差。

靜止時顯示 5120 × 2560。深度圖為 768 × 384，單位公尺，編碼為 1/(1+d)。移動時重投影並漸變至下一張，深度邊界可能出現暫時拉伸。此方式不含移動物件或新視角下被遮擋的表面。分隔的陽台及淋浴區請從選單或平面圖進入。
