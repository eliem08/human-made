// human-made for VS Code: records how each Markdown or plain-text file is written, then saves the session next to
// it so `human-made certify notes.md.session.jsonl notes.md --author "..."` can sign it.
"use strict";

const vscode = require("vscode");
const { Recorder } = require("./recorder");

const recorders = new Map(); // document uri -> Recorder
const KINDS = new Set(["markdown", "plaintext"]);

function activate(context) {
  const status = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Right, 100);
  status.command = "humanMade.saveSession";
  context.subscriptions.push(status);

  const show = () => {
    const ed = vscode.window.activeTextEditor;
    const rec = ed && recorders.get(ed.document.uri.toString());
    if (!rec) return status.hide();
    const t = rec.totals();
    status.text = `$(pencil) human-made: ${t.insert} typed, ${t.paste} pasted`;
    status.tooltip = "Recording how this file is written (counts only, never the text). Click to save the session.";
    status.show();
  };

  context.subscriptions.push(
    vscode.workspace.onDidChangeTextDocument((e) => {
      if (!KINDS.has(e.document.languageId) || e.document.uri.scheme !== "file") return;
      const key = e.document.uri.toString();
      if (!recorders.has(key)) recorders.set(key, new Recorder());
      const rec = recorders.get(key);
      const replay = e.reason === vscode.TextDocumentChangeReason.Undo || e.reason === vscode.TextDocumentChangeReason.Redo;
      for (const c of e.contentChanges) (replay ? rec.undo(c) : rec.change(c));
      show();
    }),
    vscode.window.onDidChangeActiveTextEditor(show),
    vscode.commands.registerCommand("humanMade.saveSession", async () => {
      const ed = vscode.window.activeTextEditor;
      const rec = ed && recorders.get(ed.document.uri.toString());
      if (!rec || !rec.events.length) {
        return vscode.window.showInformationMessage("human-made: nothing recorded for this file yet.");
      }
      if (ed.document.isDirty) await ed.document.save();
      const target = vscode.Uri.file(ed.document.uri.fsPath + ".session.jsonl");
      await vscode.workspace.fs.writeFile(target, Buffer.from(rec.jsonl(), "utf8"));
      vscode.window.showInformationMessage(
        `human-made: session saved to ${target.fsPath}. Certify it with: human-made certify "${target.fsPath}" "${ed.document.uri.fsPath}" --author "Your Name"`
      );
    }),
    vscode.commands.registerCommand("humanMade.resetSession", () => {
      const ed = vscode.window.activeTextEditor;
      if (ed) recorders.delete(ed.document.uri.toString());
      show();
    })
  );
  show();
}

function deactivate() {}

module.exports = { activate, deactivate };
