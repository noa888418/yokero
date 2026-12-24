# 実行可能ファイルの作成方法

## ゲームの起動

ルートフォルダーの `yokero.exe` をダブルクリックしてください。
画像・効果音・BGMを含むため、Pythonのインストールは不要です。
`scores.json` は実行ファイルと同じフォルダーに保存されます。

## ソースを変更した後の更新

`yokero.exe` はビルド時点のゲーム内容を含みます。
`main.py`、`images/`、`sounds/` を変更したら、ゲームを終了して
`build.bat` を実行してください。ソース変更の自動取り込みやネット経由の自動更新は行いません。

初回のみ、ビルド用のPython環境で以下を実行します。

```powershell
python -m pip install -r requirements.txt pyinstaller Pillow
```

ビルドは `yokero.spec` を使い、最新のソース・画像・音声をまとめて
`dist/yokero.exe` を生成します。続けてこのEXEでタイトル画面とプレイ画面を
描画し、画像・効果音・BGMの読み込みを検査します。検査に成功すると
ルートの `yokero.exe` を更新します。検査中はウィンドウも音も出ません。
自動実行時は `build.bat --no-pause` で完了後のキー入力待ちを省略できます。

## 動作確認

開発環境では次のコマンドで当たり判定、序盤の出現間隔、速度とリトライを確認できます。

```powershell
python -m unittest discover -s tests -v
```

EXE単体の素材検査は、EXEを置いたフォルダーでPowerShellから実行できます。
終了コードが `0` なら成功です。失敗した場合は開発環境で
`python main.py --check-assets` を実行すると、読み込みエラーを確認できます。

```powershell
$check = Start-Process -FilePath .\yokero.exe -ArgumentList '--check-assets' -WindowStyle Hidden -Wait -PassThru
$check.ExitCode
```

## 配布

更新済みの `yokero.exe` 単体で配布できます。
スコアを保存できる、書き込み可能なフォルダーに置いてください。
既存のスコアを引き継ぐ場合は、同じフォルダーの `scores.json` を残してください。
販売前には、Python未導入のWindows環境でEXEだけを起動し、実際の表示・音声、
操作、リトライ、再起動後のスコア保存も確認してください。
