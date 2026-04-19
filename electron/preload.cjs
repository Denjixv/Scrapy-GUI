const { contextBridge, ipcRenderer } = require("electron");

contextBridge.exposeInMainWorld("scrapyGui", {
  checkRuntime: () => ipcRenderer.invoke("bootstrap:check"),
  ensureRuntime: () => ipcRenderer.invoke("bootstrap:ensure"),
  installPythonWinget: () => ipcRenderer.invoke("bootstrap:wingetPython"),
  startBackend: () => ipcRenderer.invoke("backend:start"),
  stopBackend: () => ipcRenderer.invoke("backend:stop"),
  getSuperWebScrapperInfo: () => ipcRenderer.invoke("scrapyCompanion:superInfo"),
  openSuperFolder: () => ipcRenderer.invoke("scrapyCompanion:openFolder"),
  openSuperDistribution: () => ipcRenderer.invoke("scrapyCompanion:openDistribution"),
  runSuperWebScrapper: () => ipcRenderer.invoke("scrapyCompanion:run"),
});
