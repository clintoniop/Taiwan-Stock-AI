# Taiwan Stock AI · 台股看盤與多模型分析

[English](README.md) · **繁體中文**　|　[最新版本](https://github.com/clintoniop/Taiwan-Stock-AI/releases/latest) · [MIT 授權](LICENSE)

[![Tests](https://github.com/clintoniop/Taiwan-Stock-AI/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/clintoniop/Taiwan-Stock-AI/actions/workflows/test.yml)

在瀏覽器追蹤上市、上櫃行情和買賣五檔。想比較不同模型的判讀時，讓它們讀取**同一份行情快照與提示詞**，就不會因為取樣時間不同而看見不同價格。

**Python 3.10 以上即可看盤。** 不需額外套件、券商帳戶或 AI 金鑰。分析與 Telegram 推播預設關閉，不提供下單功能。

![台股看盤：六檔行情、當日高低區間及買賣五檔](docs/dashboard-zh.png)

*盤後實際畫面。右上角是擷取時間，最後一欄是交易所行情時間。*

## 快速啟動

```sh
git clone https://github.com/clintoniop/Taiwan-Stock-AI.git
cd Taiwan-Stock-AI
python app.py serve --lang zh
```

開啟 **http://127.0.0.1:8848/**。點欄名排序，點選股票查看買賣五檔。瀏覽器會記住語言選擇。公司名稱沿用交易所中文名稱，紅漲綠跌。按 Ctrl+C 停止。

| 用途 | 指令 |
| --- | --- |
| 自訂看盤清單 | `python app.py serve --symbols 2330,0050,otc_6488 --interval 15 --lang zh` |
| 保存最新快照 | `python app.py collect` |
| 下載單月日線（僅上市，預設本月） | `python app.py history --symbols 2330 --month 202607` |
| 輸出繁中日報 | `python app.py report --lang zh` |
| 執行離線測試 | `python -m unittest discover -s tests -v` |

## 系統架構

![行情快照用於看盤與日報；日線獨立存檔，模型與推播需另行啟用](docs/architecture.svg)

`serve` 從交易所收集資料，儀表板只讀取本機快照。`report` 另抓一次行情；只有加上 `--models` 才把快照送到指定模型，加上 `--telegram` 才把日報送到指定聊天室。兩個選項可以單獨或一起使用。

### 1 · 台股資料自動收集

最多 20 檔，逗號分隔，代號開頭的零要保留。預設上市 `tse_`，上櫃加 `otc_`，例如 2330 台積電、0050 元大台灣50、6488 環球晶。`serve` 持續擷取，關閉分頁仍會收集；`collect` 收一次。兩者都在檔案寫完才取代 `output/latest.json`。也能由自己的排程器定時執行 `collect` 或 `report`。上例 `history` 寫入 `output/tse_2330-202607.json`，可用 `--out` 指定資料夾。

[證交所 MIS](https://mis.twse.com.tw/) 快照提供台北時間、成交、參考價、漲跌幅、開高低、成交張數和五檔。[證交所 STOCK_DAY](https://www.twse.com.tw/zh/trading/historical/stock-day.html) 日線成交量單位是**股**。外部服務可能改版、限流或延遲。使用、傳送或轉載市場資料前請確認來源授權。

### 2 · 即時看盤儀表板

所有本機分頁共用同一個收集程序。台北時間週一至週五 08:59–13:31 預設每 15 秒更新（最低 10 秒），其餘時段間隔至少 5 分鐘。網頁每 3 秒查詢本機狀態。這是輪詢快照，不是逐筆串流；擷取時間與成交時間分開顯示。

- **近期成交**：一般交易時段的成交價，來源時間距今不超過 90 秒。**延遲**：更早的盤中資料。
- **快照**：非當日或已收盤。**缺資料**：沒有合格成交價，不以買一價冒充成交。更新失敗另有警示。
- 最新快照會覆寫，不是歷史紀錄。請勿將本機伺服器直接對外開放。

### 3 · 多模型 AI 分析框架

將 [`models.example.json`](models.example.json) 複製為 `models.json`，填入自己的模型代號和相容 Chat Completions 的完整端點。遠端 HTTPS 服務需在每筆設定加入 `"key_env": "MY_PROVIDER_KEY"`，再設定該環境變數。同名模型可用不同的 `label` 區分。明文 HTTP 只允許本機。**執行前先核對設定**，因為它決定哪個服務會收到行情及指定的金鑰。

```sh
python app.py report --models models.json --lang zh
```

支援 1 至 8 個模型，共用同一份行情和提示詞，分別列出回答。附加 `--telegram` 可將分析一併推播。外部模型可能收費，不會自動換模型或交易。結束碼 `0` 成功、`1` 執行失敗、`2` 模型部分或全部失敗，或指令參數有誤。模型可能出錯，請核對資料來源。

### 4 · Telegram 推播

透過 **@BotFather** 建立機器人並與它開啟對話，將 `DR_TELEGRAM_TOKEN` 和 `DR_TELEGRAM_CHAT`（收件聊天室 ID）設在環境變數或密鑰管理工具，不會自動讀取 `.env`。執行 `python app.py report --lang zh --telegram` 即傳送一次。每段成功後會取得訊息 ID，若中途失敗，前段可能已送出。不要把金鑰提交到儲存庫或貼在問題單。

## 參與開發

提交修改前請執行離線測試。回報行情異常時請附市場別、台北時間及預期結果，不附帳戶資料或憑證。請保留可重現的資料口徑，區分來源時間與擷取時間。

## 授權

本專案程式碼採用 [MIT 授權](LICENSE)。市場資料權利仍屬原提供者，請依其使用條款處理。
