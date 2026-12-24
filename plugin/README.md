# shumai-reader

```sh
dbx upload   # 选择发布域，默认选中个人
dbx status   # 查看绑定和版本
dbx pull     # 拉回线上最新版本
```

上传当前源码到企业草稿用 `dbx upload --source enterprise`。标准协议插件也可用 `dbx upload --source store` 上传商店草稿。上传不会自动提审，也不会改变下次上传的默认选项。

根目录 `project.json` 的 `resourceId` 记录个人资源 ID，`bindings` 记录商店和企业的工程 ID。用 `dbx config list` 查看各发布域的绑定信息。克隆已关联个人资源的工程后，运行 `dbx pull` 建立本机的同步记录。详见 [开发 Skill](.agents/skills/doubao-plugin-creator/SKILL.md)。
