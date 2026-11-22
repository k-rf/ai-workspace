---
trigger: model_decision
description: "Notion のページ・データベースを検索・閲覧・作成・更新するとき、Personal ワークスペース（notion-personal_mcp）を使うべきか判断するために適用する。"
---

# Notion Personal ワークスペース（`notion-personal_mcp`）

このプラグインは **Personal ワークスペース**（Business プラン・Workspace MCP Token 接続）向けの MCP サーバー `notion-personal_mcp` を提供する。

## 使う場面

- ユーザーが **Personal（個人用）** のメモ・ナレッジ・タスク・ドキュメント・データベースの検索や編集を依頼したとき。
- 共有された Notion URL や文脈が Personal ワークスペースのものだと分かるとき。
- （必要に応じて、Personal 固有のプロジェクト名・データベース名・キーワードをここに追記する。）

## 使い分けの注意

- Club ワークスペース向けサーバー（`notion-club_mcp`）も有効な場合、どちらのワークスペースを対象とするか曖昧なままページを作成・更新せず、先にユーザーへ確認する。
- 横断検索を明示された場合のみ、有効な両方のサーバーを検索する。
