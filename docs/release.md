# 发布流程（维护者）

仓库自带两条流水线，发布说明放在这里，不占用 README。

## 流水线

| 文件 | 触发条件 | 行为 |
| --- | --- | --- |
| `.github/workflows/build.yml` | push 到 `main`/`dev`（改动 `**.py` 或自身时）、手动触发 | 构建各平台产物，上传为 Actions artifact，不发布 |
| `.github/workflows/release.yml` | push `v*` 标签 | 复用 build.yml 构建，创建 GitHub Release 并上传全部安装包 |
| `.github/workflows/release.yml` | 手动触发 | 只构建，不发布 |
| `.github/workflows/test.yml` | push 到 `main`/`dev`（改动 `**.py` 或自身时）、手动触发 | 跑测试并上传覆盖率 |

`release.yml` 通过 `workflow_call` 调用 `build.yml`，构建矩阵只维护一份。

## 发版

1. 修改 `LDDC/common/version.py`：

   ```python
   __version__ = "v0.9.3"
   ```

2. 提交并推送：

   ```bash
   git add LDDC/common/version.py
   git commit -m "chore: bump version to v0.9.3"
   git push origin main
   ```

3. 打同名标签并推送：

   ```bash
   git tag v0.9.3
   git push origin v0.9.3
   ```

4. 等待 Actions 完成，Release 会带上 Linux（x64/arm64 `.deb`）、macOS（x64/arm64 `.dmg`）、Windows（`.zip` 与 onefile `.zip`）。

标签与 `version.py` 不一致时，`publish` 任务会在下载产物前失败并提示，避免资产文件名和 Release 版本对不上。

## 产物命名

由 `build_helper.py --task get_version` 提供版本号，格式为：

```
LDDC-<version>-windows-amd64.zip
LDDC-<version>-windows-amd64-onefile.zip
LDDC-<version>-macos-x86_64.dmg
LDDC-<version>-macos-arm64.dmg
LDDC-<version>-linux-amd64.deb
LDDC-<version>-linux-arm64.deb
```

## 常见问题

- **重跑发布**：在 Actions 里对失败的 `release LDDC` 运行点「Re-run all jobs」，`publish` 会覆盖已存在的同名 Release 资产（`gh release upload --clobber`）。
- **只想验证构建**：手动触发 `release LDDC`，或等 push 触发的 `build LDDC`。
- **macOS 任务长时间排队**：托管 macOS runner 数量有限，属正常现象；超时会自动失败，可重跑。
- **缺少 Release 权限**：仓库 Settings → Actions → General → Workflow permissions 需允许 `Read and write permissions`，否则 `publish` 无法创建 Release。
