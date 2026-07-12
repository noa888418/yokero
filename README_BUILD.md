# 実行可能ファイルの作成方法

Pythonがインストールされていない環境でもゲームを遊べるようにするには、実行可能ファイル（.exe）を作成する必要があります。

## 手順

1. **必要なパッケージをインストール**
   ```bash
   pip install -r requirements.txt
   pip install pyinstaller
   ```

2. **実行可能ファイルを作成**
   ```bash
   build.bat
   ```
   または手動で：
   ```bash
   pyinstaller --onefile --windowed --name yokero --add-data "images;images" --icon="images\pod.png" main.py
   ```

3. **実行**
   - `yokero.exe` をダブルクリックするか
   - `run.bat` を実行（自動的に .exe を探して実行します）

## 配布方法

**最初から実行可能ファイルが含まれている場合：**
- `yokero.exe` をダブルクリックするだけで遊べます
- `images\` フォルダも一緒に配布してください

**実行可能ファイルを作成する場合（開発者向け）：**
- `build.bat` を実行すると、`dist\yokero.exe` が作成され、ルートディレクトリにも `yokero.exe` がコピーされます
- ルートディレクトリの `yokero.exe` をリポジトリに含めることで、他の人がビルドせずに遊べます

`scores.json` は自動的に作成されるので、配布に含める必要はありません。

