# OC2 MOD Manager 仓库源配置指南

本文面向《胡闹厨房 2》MOD 作者和仓库源维护者，说明如何制作、分享和维护管理器能够读取的 TOML 仓库源。

一个 MOD 仓库条目通过 `provider`、`username`、`repository` 指定 GitHub、Gitee 或 GitCode 项目，可选择下载 Release 资产或指定分支中的单个文件。仓库源文件可以包含多个 MOD 仓库，也可以引用其他仓库源，组织成父源和子源。具体 MOD 仓库不填写 `url`；仓库源和代理来源继续使用 `url` 指向文件。

## 配置示例

| 用途 | 示例 |
| --- | --- |
| MOD 父源引用子源 | [MOD 源入口](examples/mods-example.toml) · [MOD 子源](examples/mods-skiploading.toml) |
| 地图索引、单仓单图和共享发布仓 | [地图源入口](examples/maps-example.toml) · [固定 tag 地图子源](examples/maps-document.toml) |
| 依赖、兼容、插件目录冲突和普通文件冲突 | [关系写法一览](#声明依赖冲突和兼容) · [按路径声明普通文件冲突](#按路径声明普通文件冲突) |
| 地图 Release 正文 | [逐关中英文名、依赖和冲突](examples/map-release-note.md) · [地图制作指南](docs/map-sources.md) |
| 官方 MOD 永久换仓 | [跳过启动片头](mods/mods-azhe-others.toml#L710) |
| 官方 MOD 地区切换 | [GitHub 国际条目](mods/mods-guojia99.toml#L3) · [Gitee 中国大陆条目](mods/mods-guojia99.toml#L625) · [附件摘要](mods/mods-guojia99.toml#L1247) |

使用示例时，按实际仓库、包名和插件身份填写字段。父源与相对路径引用的子源要一起发布。上面的示例文件独立于生产入口 [mods.toml](mods.toml) 和 [maps.toml](maps.toml)。

## 请求计划与地区默认值

源文档顶部可以声明 `type = "mod"` 或 `type = "map"`。MOD 入口只接受 MOD 源，地图入口只接受地图源。旧文件省略时由入口补齐。具体计划定义集中在官方 `network-plans.toml` 的 `[[request_plans]]` 中，`[[default_plans]]` 登记 provider、type 和地区对应的计划 ID。

```toml
type = "mod"

[network_plan]
mainland = "github-mainland"
international = "github-public"
```

地区键使用 `mainland`、`international`；`github-public` 中的 public 是计划名的一部分。未写的地区自动取默认表：GitHub 中国大陆使用 `github-mainland`，国际地区使用 `github-public`；Gitee、GitCode 两地区分别使用各自的 `gitee-public`、`gitcode-public`。

`default_plans` 和 `request_plans` 的 `type` 支持列表：相同策略可写 `type = ["mod", "map"]`，同时适用于 MOD 和地图。旧的 `type = "mod"` / `"map"` 单字符串仍可读取。源文档和具体仓库自身的 `type` 继续表示单一职责。

```toml
[[default_plans]]
type = ["mod", "map"]
provider = "github"
mainland = "github-mainland"
international = "github-public"
```

当前三平台的公开 MOD/地图合用四份计划（GitHub 分大陆和国际）；清雨青雪地图的代理专用计划保持 `type = ["map"]` 并独立引用。以后某类仓库需要不同策略时，再建立对应类型的计划，并调整默认映射或源级引用。同 provider 的默认映射类型不能重叠，所引用计划必须支持映射中的全部类型；空列表、重复类型和未知类型会被拒绝。

合并后的计划使用不带 mod/map 后缀的 ID。计划的 `aliases` 保存旧 `*-mod`、`*-map` ID，已有源引用仍能解析并继续局部覆盖，不保留重复计划；别名与计划 ID 使用同一命名空间，不能冲突。

源、子源和具体仓库均可设置 `network_plan`；优先级为具体仓库、最近源/父源、默认表。地区值既可为字符串计划 ID，也可为对象。例如在一个 `[[mods]]` 条目内：

```toml
network_plan.mainland = "github-mainland"
network_plan.international = { id = "github-public", release = { race = false, max_parallelism = 1, download_threads = 4 } }
```

API 计划可在 `[request_plans.api]` 中设置 `cache_seconds`，单位为秒；来源计划的局部 `api.cache_seconds` 覆盖按同一层级继承。该值只控制客户端缓存，不修改代理或 CDN 配置。成功响应若提供 `Age` 与有效缓存时长，客户端以计划 TTL 和 CDN 剩余 TTL 中较长的截止时间缓存；分页列表采用所有页面中最早的截止时间。未声明时兼容旧行为，默认 300 秒。当前内置 API 计划显式使用 120 秒。

也可以写 `network_plan.international.release = { race = false, max_parallelism = 1, download_threads = 4 }`，继承当前计划的候选路由并覆盖这三项。原计划已经顺序下载时，可只覆盖 `download_threads`。未写的地区、策略和字段继续继承；显式写 `id` 则从该计划重新开始，不继承父源的局部覆盖。`route` 数组整体替换。代理只能引用受信清单中的 ID，源不能定义全局代理。

源条目不再声明顶层 `download_threads`。计划的 `release.download_threads`、`raw.download_threads` 控制单个候选的分片数（1–32）；`max_parallelism` 控制完整文件候选并发（1–3）。`race = true` 时每候选必须单线程；顺序模式要求 `max_parallelism = 1`，按 route 顺序尝试并在成功后停止。当前所有内置计划默认单线程。未知 ID、provider/type 不匹配、错误代理职责及非法并发组合会被拒绝。旧配置的顶层线程字段只兼容读取，不决定下载行为，也不再导出。

MOD 与地图 Release 支持经典分卷 ZIP：例如 `example_v1.z01`、`example_v1.z02`、`example_v1.zip` 必须上传在同一个 Release，安装规则仍匹配最后的 `.zip`。管理器按完整文件名去掉 `.zip` 后的名称精确查找分卷，要求从 `.z01` 连续编号（最多 `.z99`），拒绝缺号、重复和越界；没有匹配分卷时保持普通单文件下载。分卷 ZIP64 与 `.zip.001` 格式暂不支持。

最多两卷同时下载，每卷继承 Release 请求计划的候选、线程及代理设置，候选耗尽后最多额外重试三次；每卷校验已知大小和可用 SHA-256，全部成功后修正 ZIP 磁盘与偏移并校验完整 ZIP，再进入原安装流程。下载浮层分别显示唯一字节总进度、各卷状态、整卷重试及候选尝试，取消或失败会清理本次下载的临时文件。

API 请求按所选计划排列。官方 API 使用仓库适用的 Token 或匿名访问，代理请求始终匿名。受信计划随应用内置，也可随选中的官方源更新。客户端读取已发布或内置的计划。

粘贴安装时，平台 Release 和 Raw 链接按平台、地区及 MOD/地图选择默认计划。其它直链沿用直接下载。带查询参数的文件链接只使用计划中的直连步骤，保护链接中的访问凭据。BepInEx 固定安装包按实际附件平台和地区选择默认 Release 计划。MOD README 的默认分支使用仓库 API 计划，正文使用同一仓库的 Raw 计划。API、README 和小型地图源文档的每个候选独立使用设置中的 API 超时。大文件使用设置中的首字节超时，收到数据后可继续传输。

### 头像请求

头像也是计划的子策略，写在同一个 `[[request_plans]]` 的 `[request_plans.avatars]` 下，与 `api`、`release`、`raw` 同级。以下片段应放在已有 GitHub 计划内：

```toml
[request_plans.avatars]
url_template = "https://github.com/{owner}.png"
route = [{ kind = "direct" }, { kind = "proxy", id = "cdn-akaere-avatar" }]
max_parallelism = 1
```

`url_template` 固定为对应平台的 `https://github.com/{owner}.png`、`https://gitcode.com/{owner}.png` 或 `https://gitee.com/{owner}.png`，用户名按路径段编码。GitHub 先直连，再按 route 顺序尝试 `intent = "avatar"` 的代理，成功立即停止；Gitee、GitCode 只允许直连。头像不竞速、不分片，`race` 省略或为 false，`download_threads` 省略或为 1，`max_parallelism` 必须为 1。不能引用 Raw/Release/API 代理。

头像按平台与用户名共享，使用该平台当前地区默认 MOD 计划的 avatars 子表；当前 MOD/map 共用计划，因此两类仓库显示相同头像。仓库的局部 `network_plan` 覆盖仍适用于 API/Release/Raw，不改变共享头像策略。缺少 avatars 的旧计划可读取，但没有头像下载能力。头像保留 12 小时磁盘缓存与同用户名请求合并，失败时显示平台图标。

## 仓库源和导出配置的区别

仓库源是一个供程序在线读取的 TOML 文件，可以包含一个或多个 `[[mods]]` 条目，也可以通过 `[[mod_sources]]` 条目继续声明其他仓库源。程序读取仓库源后，会保存并刷新其中的仓库源，再读取这些子仓库源中的仓库。

```toml
[[mods]]
provider = "github"
username = "example"
repository = "my-mod"
download_mode = "release"
region = "global"
channel = "all"
install_target = "BepInEx/plugins"
plugin_guid = "com.example.my-mod"
local_product_name = "My MOD"
local_original_filename = "MyMod.dll"
version_regex = ''
max_release_count = 10
enabled = true

name_i18n.zh-CN = "我的 MOD"
name_i18n.en = "My MOD"
group_i18n.zh-CN = "内容拓展"
group_i18n.en = "Content Expansion"
note_i18n.zh-CN = ""
note_i18n.en = ""

[[mods.asset_rules]]
type = "exact"
value = "MyMod.dll"
```

仓库的 `name_i18n`、`group_i18n`、`note_i18n` 都必须包含 `zh-CN`（`name_i18n.zh-CN` 不能为空）。界面语言缺失时回落到 `zh-CN`；旧的单语 `name` / `group` / `note` 仍可读取，加载时自动折叠进对应的 `zh-CN`，新文件不要再写它们。

若 MOD 文件直接保存在分支中，使用 `repository_file` 模式。管理器根据平台、用户名、仓库名、分支和相对路径生成 Raw 下载地址：

```toml
[[mods]]
provider = "github"
username = "gua248"
repository = "Overcooked2-ManyRecipes"
download_mode = "repository_file"
branch = "master"
file_path = "bin/Release/OC2ManyRecipes.dll"
plugin_guid = "dev.gua.overcooked.manyrecipes"
local_product_name = "OC2ManyRecipes"
local_original_filename = "OC2ManyRecipes.dll"
install_target = "BepInEx/plugins"
enabled = true

name_i18n.zh-CN = "OC2 Many Recipes"
group_i18n.zh-CN = ""
note_i18n.zh-CN = ""
```

GitHub 文件地址按 `https://github.com/{username}/{repository}/raw/refs/heads/{branch}/{file_path}` 拼接，Gitee 按 `https://gitee.com/{username}/{repository}/raw/{branch}/{file_path}` 拼接。文件模式不读取 Release，也不使用 Release 频道或资产匹配规则；安装文件名取相对路径末尾的文件名。

两种下载模式都可以填写 GUID、产品名称和原始文件名，供管理器识别已经安装的本地 MOD。仓库文件模式没有 Release 版本记录，因此不会检测 Release 更新；在 MOD 管理页显示“不是 Release 资产, 无法检测更新”。

仓库源不需要，也不应该添加下面这些导出配置包字段：

- `format`
- `schema_version`
- `exported_at`

这些字段只属于软件“导出配置”生成的完整配置包。完整配置包用于在另一台管理器中导入，不能直接替代仓库源文件。

仓库源可以使用 `.toml` 或 `.oc2repo.toml` 扩展名，例如 `mods.toml` 或 `my-repositories.oc2repo.toml`。文件必须使用 UTF-8 编码；对外分享时，入口地址必须能够通过公开的 HTTP 或 HTTPS 地址返回 TOML 原文。

### 在仓库源中声明其他仓库源

仓库源文件可以使用 `[[mod_sources]]` 声明子仓库源。子仓库源会在父仓库源刷新成功后自动加入仓库管理，并继续递归刷新：

```toml
[[mod_sources]]
id = "azhe-hostutilities"
url = "mods/mods-azhe-hostutilities.toml"
builtin = true

[mod_sources.nickname_i18n]
zh-CN = "阿哲 - 街机MOD - 小红书 @Azhe是阿哲 - ID:5566308341"
zh-TW = "阿哲 - 街機MOD - 小红书 @Azhe是阿哲 - ID:5566308341"
en = "Azhe - HostUtilities MOD - RedNote @Azhe是阿哲 - ID:5566308341"
ko = "Azhe - 아케이드 MOD - RedNote @Azhe是阿哲 - ID:5566308341"
ja = "Azhe - アーケード MOD - RedNote @Azhe是阿哲 - ID:5566308341"

[[mod_sources]]
id = "gua"
url = "https://gitee.com/example/mod-releases/raw/main/repositories-gua.toml"

[mod_sources.nickname_i18n]
zh-CN = "G_U_A"
```

示例中的 `example` 是占位符，请替换为实际的仓库所有者。多语言表属于紧邻它之前的那个 `[[mod_sources]]`；声明下一个源时，需要重新写 `[[mod_sources]]`。

### 仓库源字段

| 字段 | 是否必填 | 说明 |
| --- | --- | --- |
| `id` | 是 | 源的唯一标识，同一源文件中不能重复。建议使用字母、数字、点、短横线和下划线，首字符使用字母或数字。 |
| `nickname_i18n` | 新文档必填 | 多语言昵称表，建议明确包含非空 `zh-CN`；旧声明的兼容规则见下文。使用[支持的 12 种语言键](#多语言名称分组和简介)。 |
| `note_i18n` | 否 | 安装页源标题旁的多语言说明；与昵称采用同一语言回退顺序，省略或内容为空时不显示，不从仓库地址生成说明。 |
| `url` | 是 | 完整 HTTP(S) 直链，或相对于当前源所在仓库的文件路径。 |
| `region` | 否 | `cn` 仅中国大陆，`global` 仅国际地区；省略时对所有地区显示。 |
| `builtin` | 否 | 子源是否继承父源的内置保护，普通自定义源通常省略。使用布尔值 `true` / `false`。 |

展示昵称时依次选择当前界面语言、英文、简体中文、表里第一个非空值，最后使用单语镜像。为兼容旧文件，解析时优先使用 `zh-CN`，缺失时使用表里第一个非空翻译，再使用旧单语 `nickname`；解析后会补齐 `nickname_i18n.zh-CN` 和镜像值，没有任何非空昵称才报错。新文件建议明确填写非空 `zh-CN`，不要再写旧单语字段。

`region` 的新文档统一使用 `cn` / `global`；省略或 `region = ""` 适用于两地区。历史 `chinese_mainland` / `international`（以及旧别名）仍兼容读取，保存时归一为新值。父源与条目的地区限制必须同时满足；不匹配的源既不展示，也不读取其下级文档或刷新其中条目。`network_plan.mainland` / `network_plan.international` 是请求计划选择字段，字段名保持不变。

`region` 根据电脑地区设置筛选源，与界面语言无关：只想翻译同一个源的标题时，添加多语言表即可，不需要为了翻译重复声明源。同一 URL 可以按不同地区声明多个源，但每个源必须使用不同的 `id`。

`builtin` 不能把普通自定义源变成受保护的内置源。内置父源的子源默认继承保护；子源显式填写 `builtin = false` 后，该子源及其后代不再继承保护，后代即使填写 `builtin = true` 也不能重新开启保护。兼容已有的 `"true"` / `"false"` 字符串写法，但新文件建议使用布尔值。

嵌套源不需要填写 `parent_id`，管理器会根据声明它的父源维护父子关系。源文件成功解析后，管理器会先展示其中的仓库和子源，再分别刷新 Release 和子源内容；某一项失败不会阻止其他项展示。如果父源移除了某个子源，下次刷新也会移除该子源及其下级内容。不要让子源引用自身或循环引用父源。

### 子源地址和相对路径

`url` 填写完整 HTTP(S) 地址时，管理器直接请求该地址。填写文件路径时，按以下规则解析：

| `url` 写法 | 解析位置 |
| --- | --- |
| `mods/child.toml` | GitHub/Gitee raw 或 Cloudflare、EdgeOne 官方代理地址所属仓库的当前分支根目录。 |
| `./child.toml` | 当前源文件所在目录。 |
| `../shared.toml` | 当前源文件所在目录的上一级，不能越过仓库分支根目录。 |
| `https://example.com/child.toml` | 指定的完整直链。 |

例如，父源地址是 `https://gitee.com/owner/repo/raw/main/config/index.toml`：

- `url = "mods/child.toml"` 对应 `https://gitee.com/owner/repo/raw/main/mods/child.toml`。
- `url = "./child.toml"` 对应 `https://gitee.com/owner/repo/raw/main/config/child.toml`。
- `url = "../shared.toml"` 对应 `https://gitee.com/owner/repo/raw/main/shared.toml`。

GitHub 支持 `/raw/main/`、`/raw/refs/heads/master/` 和 `raw.githubusercontent.com` 形式，路径会保留当前分支或标签。普通 HTTP(S) 文件地址按当前文件目录解析相对路径。完整直链指向另一仓库后，该文件声明的后续子源也从新仓库解析。Raw 链接跳转到 CDN 时仍保留原始仓库和分支作为路径基准。

管理器自带的源也使用相同格式，普通文件路径从其资源根目录解析。维护一组源文件时，可以保留相同目录结构上传到线上，继续使用原来的相对路径；线上源不会通过相对路径读取用户电脑上的文件。

## 如何制作仓库源

### 1. 填写仓库身份

具体 MOD 仓库使用三个必填字段：

- `provider`：托管平台，填写 `github`、`gitee` 或 `gitcode`。
- `username`：仓库所属的用户或组织名。
- `repository`：平台上的实际仓库名，不能用 MOD 的显示名称代替。

例如，项目位于 `https://github.com/gua248/Overcooked2-ManyRecipes` 时，填写：

```toml
provider = "github"
username = "gua248"
repository = "Overcooked2-ManyRecipes"
```

管理器按平台自动拼接项目主页：GitHub 使用 `https://github.com/{username}/{repository}`，Gitee 使用 `https://gitee.com/{username}/{repository}`。Release 模式据此请求对应 API；打开发布页时在主页后添加 `/releases`。不要在 `username`、`repository` 中填写完整地址、`/raw` 或 `/releases` 路径，也不要在 `[[mods]]` 中添加 `url`。

若文件位于分支中，设置 `download_mode = "repository_file"`，并提供 `branch` 和 `file_path`。文件模式只支持具体文件路径，不支持通配符或正则；GitHub Raw 代理从管理器的全局 Raw 代理列表读取。仓库源与代理来源的 `url` 指向文档地址，仍按前述直链和相对路径规则填写。

### 2. 查看要安装的资产文件名

打开 Release，确认真正需要下载的文件名。例如：

- 单个插件：`MyMod.dll`
- 压缩包：`MyMod.zip`
- 带版本号的压缩包：`MyMod_v1.2.3.zip`

然后用资产规则匹配它。规则可以有多个，多个规则之间是“满足任意一个即可”。

```toml
[[mods.asset_rules]]
type = "exact"
value = "MyMod.dll"

[[mods.asset_rules]]
type = "exact"
value = "MyMod.zip"
```

### 3. 选择资产规则类型

#### 精确匹配

适合文件名固定的资产，匹配时不区分大小写：

```toml
[[mods.asset_rules]]
type = "exact"
value = "HostUtilities.zip"
```

#### 通配符匹配

支持 `*` 和 `?`，也不区分大小写：

```toml
[[mods.asset_rules]]
type = "glob"
value = "HostUtilities_*.zip"
```

#### 正则表达式匹配

使用 Rust 正则表达式语法。需要匹配整个文件名时，建议加上 `^` 和 `$`：

```toml
[[mods.asset_rules]]
type = "regex"
value = '^BepInEx\.ConfigurationManager_BepInEx5_v\d+\.\d+\.zip$'
```

单引号 TOML 字符串适合保存正则表达式，因为反斜杠不需要再次转义。正则表达式必须能够被 Rust `regex` 库解析，不能使用环视或反向引用等不支持的语法。

### 4. 设置安装目录

`install_target` 是相对于游戏目录的安装路径。在线安装以此字段为准，目标目录不存在时会创建；请根据发布文件的目录结构填写：

```toml
install_target = "BepInEx/plugins"
```

如果压缩包本身已经包含 `BepInEx` 顶层目录，可以设置为空字符串，让管理器按照压缩包内部结构安装：

```toml
install_target = ""
```

单独发布 DLL 时，通常填写 `BepInEx/plugins`。不要填写绝对路径，也不要使用 `..` 跳出游戏目录。

DLL、纯 DLL ZIP 和单个普通文件夹直接放入配置目录，保留 ZIP 内的普通文件夹名。例如 ZIP 只有 `OC2HostUtilities/` 文件夹，配置 `BepInEx/plugins` 后会得到 `BepInEx/plugins/OC2HostUtilities/`；不要在配置路径中再重复填写普通文件夹名。

混合 ZIP (文件夹和文件混合的ZIP) 会在配置路径下创建压缩包同名目录（去除 `.zip`），再将所有文件和目录按原结构放进去。例如 `HostUtilities.zip` 内有 `OCHostUtilities` 文件夹、DLL 和 README，配置 `BepInEx/plugins` 后全部放入 `BepInEx/plugins/HostUtilities/`。配置路径已指向同名包目录时 (`BepInEx/plugins/HostUtilities/`) 直接复用，避免多套一层。本地混合 ZIP 同样放入 `BepInEx/plugins/<ZIP 名称>/`。

ZIP 顶层仅有 `BepInEx/` 或 `plugins/` 时，管理器会合并其内容并替换同名文件，保留其他文件。`BepInEx/` 格式可使用空路径；`plugins/` 格式通常应配置 `BepInEx`。空路径始终表示游戏根目录，因此 `plugins/` 格式配空路径会安装到游戏根目录的 `plugins/`。目标已包含特殊目录前缀时会去除重复前缀，缺失目录自动创建；特殊目录旁有 README 等条目时，按普通混合 ZIP 完整安装。

在线重装或升级会先下载、校验新文件，再将旧安装清单对应的完整 MOD 包移入回收站（含禁用文件），最后安装新版。安装失败时尝试恢复旧包；其他包仍使用的共享文件不会移入回收站。

### 5. 填写本地 MOD 识别信息

Release 与仓库文件两种模式都使用 GUID、DLL 的 `ProductName` 和 `OriginalFilename` 将本地 MOD 绑定到仓库，三项中任意一项匹配即可；填写版本号正则时，还需满足版本条件。建议按实际 DLL 信息填写，不根据下载地址猜测：

```toml
plugin_guid = "com.example.my-mod"
local_product_name = "My MOD"
local_original_filename = "MyMod.dll"
```

如果插件没有 BepInEx GUID，保留 `plugin_guid = ""`，并至少填写 DLL 的产品名称或原始文件名。`plugin_guid` 负责识别本地插件，`asset_rules` 负责选择 Release 下载文件；仓库文件模式用 `file_path` 指定文件，不能用识别字段替代文件路径。

如果同一个 MOD 包还包含其他带有 BepInEx GUID 的 DLL，可以在对应的 `[[mods]]` 中声明：

```toml
plugin_guid = "com.example.my-mod"
bundled_plugin_guids = ["com.example.my-mod.helper", "com.example.my-mod.debug-log"]
```

管理器找到唯一匹配的主插件后，可把手动放入游戏目录的随包插件显示在同一张 MOD 包卡片中。匹配忽略首尾空白和 ASCII 大小写；列表必须填写有效且不重复的随包插件 GUID，不要把主插件的 GUID 或不带 GUID 的普通依赖 DLL 放进去。已有安装清单或独立仓库归属的插件保留原有身份；多个包同时认领同一个插件时保持独立。该声明不写入安装清单，也不会让更新或卸载自动覆盖、删除这些手动文件。

本地绑定不等于可以检测更新。只有 Release 模式会比较已安装版本与 Release 版本；仓库文件模式可以显示来源和识别信息，但不会请求 Release，也不会据此显示“最新版”或“有更新”。

### 6. 按当前 MOD 下载渠道展示仓库

每个 `[[mods]]` 都可以填写 `region`，用法与 `[[mod_sources]]` 相同：

| 配置 | 展示渠道 |
| --- | --- |
| `region = "cn"` | 仅中国大陆。 |
| `region = "global"` | 仅非中国大陆。 |
| 省略 `region` 或填写 `region = ""` | 所有地区。 |

管理器按照电脑地区设置选择当前 MOD 下载渠道，切换界面语言不会改变渠道。仓库必须同时满足自身和所属源的地区限制才会显示；例如，中国大陆源下的 `region = "global"` 仓库不会显示。想在同一源中提供国内和国际两组仓库时，源本身不要限定地区，再为各个仓库分别填写 `region`。

此字段控制仓库卡片展示、刷新、仓库统计、在线更新绑定和配置导出；不符合当前渠道的仓库不会参与这些操作，也不会删除已经安装的本地 MOD。修改仓库时，可以在二级菜单的“适用地区”中选择“中国大陆地区”“国际地区”或“全部地区”，新建仓库默认选择“全部地区”。

同名、同一 `provider` / `username` / `repository` 的仓库可以使用不同 `region` 分别声明，导入时不会因名称相同而互相覆盖。仓库字段写在所属 `[[mods]]` 下，并放在 `name_i18n`、`group_i18n` 等子表之前。

### 7. 区分版本和限制 Release 数量

`channel` 根据 Release 是否标记为预发布选择版本：`all` 同时获取正式发布和预发布，`stable` 只取正式发布，`beta` 只取预发布。省略时及新建仓库时默认使用 `all`；草稿 Release 不会使用。该字段只影响 Release 模式，不用于仓库文件下载。

如果多个仓库使用同一 GUID，但对应不同版本系列，可以用 `version_regex` 进一步限制本地绑定。例如，只允许三段数字版本绑定：

```toml
version_regex = '^\d+\.\d+\.\d+$'
max_release_count = 10
```

填写正则后，本地版本必须匹配它，并且 GUID、产品名称、原始文件名三项中至少有一项匹配，才能绑定此仓库。正则为空或省略时，不额外限制版本格式。单引号可以避免反斜杠转义；不要仅通过版本位数猜测稳定版或测试版，应按自己实际的版本命名规则填写。

`max_release_count` 是当前仓库的配置，默认 10，可填写 1 到 100。每个 `[[mods]]` 可以设置不同的数量，不会改变其他仓库的设置。

## 仓库源完整示例

下面的示例展示了分组、多语言名称、多语言简介、Markdown 简介和正则资产规则：

```toml
[[mods]]
provider = "github"
username = "BepInEx"
repository = "BepInEx.ConfigurationManager"
download_mode = "release"
channel = "all"
install_target = ""
plugin_guid = "com.bepis.bepinex.configurationmanager"
local_product_name = "BepInEx.ConfigurationManager"
local_original_filename = "ConfigurationManager.dll"
max_release_count = 10
enabled = true

name_i18n.zh-CN = "BepInEx 配置管理器"
name_i18n.zh-TW = "BepInEx 設定管理器"
name_i18n.en = "BepInEx Configuration Manager"
name_i18n.ko = "BepInEx 구성 관리자"
group_i18n.zh-CN = "前置必装"
group_i18n.zh-TW = "前置必裝"
group_i18n.en = "Required Prerequisites"
group_i18n.ko = "필수 선행 항목"
# 多行文本用三引号；缩进与换行会原样保留
note_i18n.zh-CN = """
此模组用于管理《主机实用MOD》等MOD创建的配置，其默认打开的快捷键是 F1，但可能经由《主机实用MOD》自动修改为 P。
"""
note_i18n.zh-TW = """
此模組用於管理《主機實用MOD》等MOD建立的設定，預設開啟快捷鍵為 F1，但可能會由《主機實用MOD》自動修改為 P。
"""
note_i18n.en = """
This mod is used to manage configurations created by mods such as HostUtilities. Its default hotkey is F1, but HostUtilities may automatically change it to P.
"""
note_i18n.ko = """
이 모드는 《HostUtilities》와 같은 MOD에서 생성한 설정을 관리하는 데 사용됩니다. 기본 단축키는 F1이지만, 《HostUtilities》에 의해 자동으로 P로 변경될 수 있습니다.
"""

[[mods.asset_rules]]
type = "regex"
value = '^BepInEx\.ConfigurationManager_BepInEx5_v\d+\.\d+\.zip$'

[[mods]]
provider = "gitee"
username = "ch3ngyz"
repository = "Overcooked-2-HostUtilities-Stable-Releases"
download_mode = "release"
region = "cn"
channel = "all"
install_target = "BepInEx/plugins"
plugin_guid = "com.ch3ngyz.plugin.HostUtilities"
local_product_name = "主机实用MOD (街机MOD)"
local_original_filename = "HostUtilities.dll"
max_release_count = 10
enabled = true

name_i18n.zh-CN = "主机实用 MOD（街机 MOD）稳定版"
name_i18n.zh-TW = "主機實用 MOD（街機 MOD）穩定版 - Gitee 頻道"
name_i18n.en = "HostUtilities (Arcade MOD) Stable - Gitee"
name_i18n.ko = "HostUtilities (아케이드 MOD) 안정 버전 - Gitee"
group_i18n.zh-CN = "主机实用 MOD 稳定版"
group_i18n.zh-TW = "主機實用 MOD 穩定版"
group_i18n.en = "HostUtilities Stable"
group_i18n.ko = "HostUtilities 안정 버전"
note_i18n.zh-CN = """
提供主机身份下的成员管理、语音聊天、文字聊天、黑名单管理、延迟查看、跳关、重开等提升《胡闹厨房2》游戏体验的辅助功能。
如果下载速度较慢或下载失败，也可以尝试 GitHub 渠道。
"""
note_i18n.zh-TW = """
提供主機身分下的成員管理、語音聊天、文字聊天、黑名單管理、延遲查看、跳關、重開等提升《胡鬧廚房2》遊戲體驗的輔助功能。
如果下載速度較慢或下載失敗，也可以嘗試 GitHub 頻道。
"""
note_i18n.en = """
Provides player management as the host, voice chat, text chat, blacklist management, latency display, level skipping, restarting, and other features that enhance the Overcooked! 2 gaming experience.
If the download is slow or fails, the GitHub channel can also be used.
"""
note_i18n.ko = """
호스트 권한을 통한 멤버 관리, 음성 채팅, 문자 채팅, 블랙리스트 관리, 지연 시간 확인, 스테이지 건너뛰기, 재시작 등 《Overcooked! 2》의 게임 경험을 향상시키는 다양한 보조 기능을 제공합니다.
다운로드 속도가 느리거나 실패하면 GitHub 채널을 이용할 수도 있습니다.
"""

[[mods.asset_rules]]
type = "exact"
value = "HostUtilities.zip"
```

可以参考 [仓库源入口](examples/mods-example.toml)和[街机 MOD 官方配置](mods/mods-azhe-hostutilities.toml)。`[[mods]]` 不需要手动填写 `id` 或 `source_id`，管理器会维护仓库标识和来源绑定；也可以直接复制软件导出的仓库条目，已有的 `source_id` 会被当前源的 ID 替换。

## 多语言名称、分组和简介

名称、分组、简介、**以及仓库源昵称**使用同一套多语言规则：只写多语言表，`zh-CN` 是强制兜底。

管理器与数据源支持以下 12 种语言键（TOML 区分大小写）：

- `en`：English
- `de`：Deutsch
- `fr`：Français
- `it`：Italiano
- `ko`：한국어
- `es-ES`：Español (España)
- `zh-CN`：简体中文（仓库 `name_i18n` 必填且不能为空）
- `zh-TW`：繁體中文
- `ru`：Русский
- `ja`：日本語
- `pl`：Polski
- `pt-BR`：Português (Brasil)

取值顺序：当前界面语言 → `zh-CN` → 表里第一个非空值。因为表里一定会有 `zh-CN`，所以最终一定拿得到文本。

### 名称

```toml
name_i18n.zh-CN = "主机实用 MOD"
name_i18n.zh-TW = "主機實用 MOD"
name_i18n.en = "HostUtilities"
name_i18n.ko = "HostUtilities"
```

`name_i18n.zh-CN` 缺失或为空时，整个仓库条目会被判为无效 —— 这条规则比「静默回退到某个默认名」更好排查。

旧的单语 `name` 仍可读取：加载时会自动折叠进 `name_i18n.zh-CN`。新文件不要再用它，也不要同时写单语字段和 i18n 表（i18n 表优先）。

### 分组

相同的 `group_i18n.zh-CN` 会显示在同一个可展开、可收起的分组卡片中：

```toml
group_i18n.zh-CN = "主机实用 MOD 稳定版"
group_i18n.zh-TW = "主機實用 MOD 穩定版"
group_i18n.en = "HostUtilities Stable"
group_i18n.ko = "HostUtilities 안정 버전"
```

`group_i18n` 必须存在，但 `zh-CN` 可以是空字符串（表示「不分组」）。分组名称由 TOML 决定，管理器不会根据 GUID 或仓库名称自动猜测分组。没有分组名的仓库不显示分类标题。切换界面语言不会改变分组顺序 —— 顺序沿用源文件里的声明顺序。

### Markdown 简介

`note` 和 `note_i18n` 支持 GitHub 风格 Markdown：一级至六级标题、加粗 / 斜体 / 删除线、列表、引用、分隔线、行内代码、围栏代码块、自动链接、图片 / 徽章、表格、只读任务列表和 `<details>` 折叠内容。常用语言代码块会自动高亮，未知语言保留原文；普通换行与 GitHub 一致，不会强制换成 `<br>`，需要硬换行时在行尾添加两个空格。

简介较短时直接显示在仓库卡片中，内容较长时在二级菜单中渲染。“查看 MOD 简介”、仓库 `README.md` 和安装菜单中的 Release 日志使用同一套显示规则。标题支持文档内锚点跳转，宽表格和长代码可以横向滚动。多行简介使用 TOML 三引号：

```toml
note_i18n.zh-CN = """
## 功能

- 提供主机控制
- 显示延迟
- 支持跳关
"""
```

每种语言单独填写；`note_i18n` 必须存在，`zh-CN` 可以是空字符串（表示没有简介）：

```toml
note_i18n.zh-CN = """
## 功能

- 提供主机控制
- 显示延迟
"""
note_i18n.en = "Provides host controls and latency display."
```

#### 表格、任务列表与 Mermaid

Mermaid 使用标记为 `mermaid` 的围栏代码块，无需依赖在线图形服务。例如下面的 TOML 简介会展示表格、任务列表和流程图：

````toml
note_i18n.zh-CN = '''
## 安装流程

| 项目 | 状态 |
| :--- | ---: |
| BepInEx | 必需 |
| MOD | 可选 |

- [x] 安装框架
- [ ] 安装 MOD

```mermaid
flowchart TD
    A[选择 MOD] --> B{已经安装?}
    B -->|否| C[安装]
    B -->|是| D[更新]
```
'''
````

Mermaid 也可用于 README 和 Release 日志中的流程图、时序图、饼图等。图形以只读图片显示，适配管理器深色界面和内容缩放，不执行图内脚本、回调或跳转。语法错误或超过安全限制时，会保留代码并显示提示，不影响其余文档。

安全限制：单个图形最多 50,000 字符、500 条边，每份文档最多渲染 20 个图形；不接受 Mermaid 初始化指令、YAML 前置配置、外部图片形状及 CSS 资源加载。文档中的任意脚本、内联 SVG 和交互表单仍不支持。这里的 GitHub 风格指 Markdown 内容和排版，不包括 GitHub 站点功能；数学公式、脚注等额外扩展本次未启用。

不要把访问令牌、密码、Cookie 或其他秘密信息写入 `note`、URL 或仓库源文件。

## MOD 仓库字段参考

| 字段 | 是否必填 | 说明 |
| --- | --- | --- |
| `name_i18n` | 是 | 多语言名称表，**必须包含非空的 `zh-CN`**。 |
| `group_i18n` | 是 | 分组的多语言显示名称，必须存在；`group_i18n.zh-CN` 可为空字符串（不分组）。 |
| `provider` | 是 | `github`、`gitee` 或 `gitcode`。 |
| `username` | 是 | 平台上的仓库所属用户或组织名，不填写完整 URL。 |
| `repository` | 是 | 平台上的实际仓库名，不填写 `/raw`、`/releases` 或文件路径。 |
| `download_mode` | 否 | `release` 下载 Release 资产；`repository_file` 下载指定分支内的单个文件。省略时为 `release`。 |
| `branch` | 文件模式必填 | 仓库文件模式使用的分支名，例如 `main` 或 `master`。 |
| `file_path` | 文件模式必填 | 相对分支根目录的文件路径，例如 `bin/Release/Example.dll`。 |
| `region` | 否 | `cn` 仅中国大陆，`global` 仅国际地区；省略或为空时对所有地区展示，还需满足所属源的地区限制。 |
| `channel` | 否 | 仅 Release 模式使用。`all`、`stable` 或 `beta`；省略时默认 `all`。正式版排除 prerelease，测试版只取 prerelease，全部版本包含两者；草稿 Release 不会使用。 |
| `asset_rules` | Release 模式必填 | 一个或多个 Release 资产规则，至少一条。多个规则满足任意一条即可。 |
| `install_target` | 是 | 游戏目录下的相对安装目录；空字符串表示按压缩包内部结构安装。 |
| `note_i18n` | 是 | 多语言 Markdown 简介表，必须存在；`note_i18n.zh-CN` 可为空字符串。 |
| `relations.default.rules` | 否 | 逐条声明[依赖、冲突和兼容关系](#声明依赖冲突和兼容)。 |
| `relations.by_version` | 否 | [按当前 MOD 版本覆盖](#按-release-版本覆盖)，每条规则独立写在该组的 `.rules` 下。 |
| `plugin_guid` | 声明随包插件时必填 | 主插件的 BepInPlugin GUID。未声明随包插件且 GUID 未知时，可以使用产品名称或原始文件名识别。 |
| `bundled_plugin_guids` | 否 | 随包插件的 BepInPlugin GUID 字符串数组；仅用于归组，不改变安装清单归属，缺省为空。 |
| `local_product_name` | 否 | DLL 的 ProductName，用于本地绑定。 |
| `local_original_filename` | 否 | DLL 的 OriginalFilename，用于本地绑定。 |
| `version_regex` | 否 | 本地 MOD 版本正则；填写后只有版本匹配时才会绑定，留空则忽略版本条件。 |
| `max_release_count` | 否 | 当前仓库单次获取的最大 Release 数量，范围为 1 到 100，默认 10。 |
| `type` | 否 | 仓库职责：`mod` 或 `map`；旧文档省略时由对应源入口补齐。 |
| `network_plan` | 否 | 按地区引用请求计划，也可局部覆盖其 `api`、`release`、`raw` 子项；省略时按 provider、type、地区选择默认计划。 |
| `enabled` | 是 | `true` 显示并刷新，`false` 暂停该仓库。 |

仓库源中的每个 `[[mods]]` 都可以直接来自软件的导出配置。导出内容里的 `source_id` 只代表导出时的本地来源，发布仓库源时不需要手动修改；管理器下载仓库源后会忽略这些旧值，并统一写入当前仓库源配置的唯一 ID。

## MOD 换仓与地区切换

### 永久换仓

更新新条目的仓库坐标，保留原插件的主 GUID，并填写实际 DLL 的识别信息。填写了 `version_regex` 时，已装 DLL 或旧清单所记录的 DLL 版本须匹配。旧发布线从配置移除、当前地区只有一个满足条件的新仓时，管理器可在更新或重装确认后接管旧安装清单。只有旧的单 DLL 清单时，可用清单里的文件名与 `local_original_filename` 核对身份。

官方源可在新仓的 `[[mods]]` 条目中用 `replaces` 明确声明旧坐标。以「跳过启动片头」从 Gitee 迁到 GitHub 为例。

```toml
provider = "github"
username = "CH3NGY2"
repository = "Overcooked-2-SkipLoading"
channel = "all"
plugin_guid = "com.ch3ngyz.plugin.skiploading"
replaces = [{ provider = "gitee", username = "ch3ngyz", repository = "Overcooked-2-SkipLoading", channel = "all" }]
```

每项写明旧平台、所有者、仓库和渠道。渠道须与新条目相同，当前官方源包只允许一个新条目接替这条旧发布线，并须从可达的源文档中移除旧条目。旧条目仍存在时，仅调整地区、停用条目或刷新失败都不算移除。

### 按地区配置同一个 MOD 的仓库

和街机 MOD 一样，为每个地区写一条普通的 `[[mods]]`。两条记录使用同一个主插件 GUID、发布渠道和安装目录，各自填写实际的仓库坐标和资产匹配规则。DIYLevel Web 前置的两条记录都使用 `plugin_guid = "oc2.oc2diylevelruntimewloader"`，对应的主 DLL 是 `Loader.dll`。[完整 TOML 示例](mods/mods-guojia99.toml)

| `region` | `provider` | `username` | `repository` |
| --- | --- | --- | --- |
| `cn` | `gitee` | `ch3ngyz` | `Overcooked-2-DIYLevel-Runtime-WLoader` |
| `global` | `github` | `guojia99` | `OC2DIYLevelRuntimeWLoader` |

管理器按设置中的地区显示对应记录。同一个 MOD 可以由不同的账号在不同平台发布。包含地区续接适配的构建会在同一官方源中，按主插件 GUID、Release 渠道和安装目录配对两区各自唯一的可用条目。旧清单保存的平台、账号和仓库名用于核对原安装来自哪条发布线。已安装的用户切换地区后，可在目标仓库选择同版本并确认换仓。目标包通过校验且与本地清单、实际安装文件一致时，管理器只更新清单归属，保留文件和启停状态。这项改动晚于公开版 2.5.8。

Gitee 条目使用 `[mods.release_asset_digests."<tag>"]` 记录 Release 附件的 SHA-256。键为 API 返回的附件全名。分卷包需要为每一卷分别填写摘要，包括最终的 `.zip`。管理器按构建内置的官方 WLoader 配置核对这些摘要。[分卷摘要示例](mods/mods-guojia99.toml#L1250)

## 声明依赖、冲突和兼容

先区分关系目标：**插件用 BepInPlugin GUID**；**地图用数据源明确声明的 `mapid`**；**普通文件用 `filename`**。地图 ID 是由源维护者分配的稳定字符串，不从作者、地图名、`uid`、`base_uid` 或仓库身份推导。未声明 `mapid` 的地图仍可展示和安装，但不能满足地图关系。匹配保留原拼写并忽略 ASCII 大小写。请把本图的 `mapid` 写在 `[[maps]]`、`[map_sources.map]` 或 Release 声明块的顶层，在所有子表之前。同一张地图换版本或增加镜像时保持 ID 不变。规则里的 `mapid` 则填写目标地图已公布的 ID。下文 `example.maps.*` 仅用于演示。

| 场景 | 写法 | 判定 |
| --- | --- | --- |
| 缺少某插件就不能运行 | `requires` | 必须有已启用的目标，且满足版本要求；管理器可查找可用的依赖版本。 |
| 某插件只是可选增强 | `requires` + `optional = true` | 不强制安装；缺失、停用或版本不符都不会因此阻断。 |
| 禁止某插件或某段版本共存 | `conflicts` | 已启用目标满足版本、发布线和目录条件时才冲突；不写版本就是不限版本。 |
| 可以不装，但安装并启用后只支持某些版本 | `compatible` | 目标未装或已停用时通过；已启用目标不符合条件时冲突。它不会要求安装该插件。 |
| 某处有旧资源文件就会出错 | 地图 `file_conflicts` | 按旧 `filepath` / `hash` 规则检查普通文件，不依赖插件 GUID。 |

MOD 和地图都使用 `relations`。默认规则逐条写在 `default.rules` 数组表中。按当前 MOD 或地图包版本覆盖时，每组 `by_version` 先写 `version`，再逐条写该组的 `.rules`。`>=1.0,<=2.0` 包含两个端点。命中覆盖后整组替换默认关系。

| 声明位置 | 默认规则 | 版本覆盖组 | 组内规则 |
| --- | --- | --- | --- |
| MOD 子源 `[[mods]]` | `[[mods.relations.default.rules]]` | `[[mods.relations.by_version]]` | `[[mods.relations.by_version.rules]]` |
| 地图子源 `[[maps]]` | `[[maps.relations.default.rules]]` | `[[maps.relations.by_version]]` | `[[maps.relations.by_version.rules]]` |
| 内联地图 `[map_sources.map]` | `[[map_sources.map.relations.default.rules]]` | `[[map_sources.map.relations.by_version]]` | `[[map_sources.map.relations.by_version.rules]]` |
| 地图 Release 的 `<!-- oc2-map … -->` 块 | `[[relations.default.rules]]` | `[[relations.by_version]]` | `[[relations.by_version.rules]]` |

### 插件关系示例

以下片段放在已有 `[[mods]]` 条目的字段之后；地图源改用上表的关系表名即可。先写完 `install_target`、`asset_rules`、`level_set_name` 等所属条目的字段，再写关系子表；子表后面的键不会自动回到父表。

```toml
# 必须启用此插件；不限制版本。
[[mods.relations.default.rules]]
kind = "requires"
guid = "com.example.core"

# 必须启用指定版本范围内的插件。
[[mods.relations.default.rules]]
kind = "requires"
guid = "com.bepis.bepinex.configurationmanager"
version = ">=19.0,<21.0"

# 可选增强；不装也能用。
[[mods.relations.default.rules]]
kind = "requires"
guid = "com.example.overlay"
version = ">=1.0"
optional = true

# 禁止与该插件的任意版本共存。
[[mods.relations.default.rules]]
kind = "conflicts"
guid = "com.example.replacement"

# 仅当该 GUID 的 DLL 直接位于 Legacy 目录中，并且是低于 2.0 的正式版时冲突。
[[mods.relations.default.rules]]
kind = "conflicts"
guid = "com.example.legacyloader"
location = "BepInEx/plugins/Legacy"
version = "<2.0"
prerelease = false

# 不要求安装此插件；已启用时只允许这个范围，排除有问题的 2.4.1。
[[mods.relations.default.rules]]
kind = "compatible"
guid = "com.example.integration"
version = ">=2.0,<3.0,!=2.4.1"

# 不要求安装此插件；已启用时只允许正式版，不限版本号。
[[mods.relations.default.rules]]
kind = "compatible"
guid = "com.example.widget"
prerelease = false
```

| 字段 | 规则 |
| --- | --- |
| `guid` | 插件目标填写 BepInPlugin GUID，忽略大小写。与 `mapid`、`filename` 三选一。 |
| `kind` | 建议明确写 `requires`、`conflicts` 或 `compatible`；源 TOML 省略时按 `requires` 处理。 |
| `version` | 省略、`""` 或 `"*"` 表示不限版本。可用 `>=`、`>`、`<=`、`<`、`==`（`=` 同义）、`!=`；逗号隔开的条件必须同时满足。恰好某版用 `"==1.8.7"`，不要写裸版本 `"1.8.7"`、`~=` 或 `1.x`。 |
| `optional` | 只给 `requires` 使用；省略或 `false` 是必需依赖。 |
| `prerelease` | 用于 `conflicts` 或 `compatible`；省略时正式版和测试版都纳入版本判断，`true` 匹配测试版，`false` 匹配正式版。`conflicts` 把匹配的版本列为禁止项；`compatible` 把匹配的版本列为允许项。要表达「允许两条发布线」，就省略它。 |
| `location` | GUID 冲突可指定相对游戏根目录的**目录**，只匹配 DLL 的直接父目录。不要填 DLL 路径、绝对路径、`..` 或通配符。 |

版本号可带 `v`；`1.9.8.1` 按 `1.9.8-beta.1` 比较。`requires` 通过版本区间限制版本，不写 `prerelease`。例如平台标记为预发布的 `v0.11.0` 仍满足 `>=0.11.0`，但 `v0.11.0-beta.1` 不满足；草稿不会作为安装来源。每条规则都要单独写一个数组表头。

同一 GUID 的多条 `compatible` 规则不是「任选其一」，已启用的目标必须同时满足。要允许一个区间但排除个别版本，把 `!=` 写在同一条规则里。信息不足时可能显示「未确认」，不等于已经通过或确定冲突。

### 按路径声明普通文件冲突

此功能**仅支持地图**。假设地图不能与旧的 `BepInEx/plugins/Legacy/common-old` 共存。地图子源 `[[maps]]` 中可以写：

```toml
[[maps.relations.default.file_conflicts]]
filename = "common-old"
filepath = "BepInEx/plugins/Legacy/common-old"

[[maps.relations.default.file_conflicts]]
filename = "old-layout.json"
filepath = "BepInEx/plugins/Legacy/old-layout.json"
# 这是演示摘要；使用前请替换成实际冲突文件的 SHA-256。
hash = "0123456789abcdef0123456789abcdef0123456789abcdef0123456789abcdef"
```

索引内联地图用 `[[map_sources.map.relations.default.file_conflicts]]`，Release 正文用 `[[relations.default.file_conflicts]]`。每个旧路径独占一张数组表。新版按文件名声明的依赖或冲突用 `.rules` 中的 `filename` 和可选 `location`、`hash`。文件名规则只在指定目录本层匹配，省略目录时检查 `BepInEx/plugins` 本层。若指定摘要，文件名和摘要必须同时匹配。

`filename` 是单个文件名；`filepath` 必填，是相对游戏根目录的完整文件路径（包含文件名）。只检查 `BepInEx/plugins` 下的普通文件，不接受目录、地图目录内的文件、`.dll` 或 `.dll.disabled`。DLL 冲突用前面的 `guid` 和 `location`，不要把 `filepath` 和 `location` 写进同一条规则。

- **不填 `hash`**：`filepath` 的文件名必须与 `filename` 一致。只检查声明路径，同名文件放在别处不会命中。
- **填写 `hash`**：填真实的 64 个十六进制字符的 SHA-256。先比对声明路径，有匹配时只命中该路径；否则在 `BepInEx/plugins` 下查找摘要相同的文件，可命中多份普通文件，改名或移位了也能找到。可用 PowerShell 的 `Get-FileHash -Algorithm SHA256 -LiteralPath '文件路径'` 获取摘要。
- **全目录核对完仍找不到该摘要**：才回退到 `filepath` 和 `filename` 共同匹配。即使声明路径上的文件摘要不同，也可能因路径和文件名一致而命中；扫描失败则显示未确认，不按名称回退。
- **处理冲突**：整链方案列出实际要处理的插件或文件。确认后，能安全处理的普通文件才会移入管理器回收站；已有安装清单或地图登记保护的文件不会被直接回收。

### 按 Release 版本覆盖

外层 `version` 匹配正在安装或检查的 MOD 版本或地图包版本。内层规则的 `version` 匹配目标插件或地图的版本。对 `release-tags` 地图，使用 ZIP 对应的 `mapset_version`，例如 `2.1.0`。Release tag 如 `example-dinner` 只用来定位 Release。

```toml
[[mods.relations.by_version]]
version = ">=1.8.0,<2.0.0"

[[mods.relations.by_version.rules]]
kind = "requires"
guid = "com.bepis.bepinex.configurationmanager"
version = ">=19.0"

[[mods.relations.by_version.rules]]
kind = "compatible"
guid = "com.example.integration"
version = ">=2.0,<3.0"
```

地图子源的覆盖也可以替换普通文件冲突。内联地图将每个表头的 `maps.` 换成 `map_sources.map.`。

```toml
[[maps.relations.by_version]]
version = ">=2.0,<3.0"

[[maps.relations.by_version.rules]]
kind = "requires"
guid = "dev.gua.overcooked.diylevel"
version = ">=0.11.1"

[[maps.relations.by_version.rules]]
kind = "conflicts"
guid = "com.example.legacyloader"
location = "BepInEx/plugins/Legacy"

[[maps.relations.by_version.file_conflicts]]
filename = "common-old"
filepath = "BepInEx/plugins/Legacy/common-old"
```

写明确的区间，例如 `">=2.0,<3.0"`；没有命中时用默认关系。多个命中时取**下限最高**的区间，下限相同取先出现的。命中的表**整体替换**默认关系，地图的默认 `file_conflicts` 也一并被替换。新版仍要沿用的依赖、冲突和文件规则，必须在覆盖表里重写。

### 地图 Release 正文完整示例

`release-tags` 模式把下面的隐藏块放在对应地图的 Release 正文里，只复制 `<!-- oc2-map` 到 `-->`。当前地图 `example.maps.dinner` 引用[另一张示例地图](examples/maps-document.toml)。顶层字段放在关系表前，`asset_versions` 从旧到新，末项最新。

```markdown
<!-- oc2-map
level_set_name = "ExampleDinner"
author = "ExampleAuthor"
mapid = "example.maps.dinner"
asset_versions = [
  { mapset_version = "1.0.0", info_version = "1.0.0" },
  { mapset_version = "2.0.0", info_version = "2.0.0" },
]

[[relations.default.rules]]
kind = "requires"
mapid = "example.maps.breakfast"
version = ">=1.0"

[[relations.default.rules]]
kind = "conflicts"
filename = "old-layout.json"
location = "BepInEx/plugins/Legacy"

[[relations.by_version]]
version = ">=2.0,<3.0"

[[relations.by_version.rules]]
kind = "requires"
guid = "dev.gua.overcooked.diylevel"
version = ">=0.11.1"
-->
```

本例的 2.x 只要求 DIYLevel，默认的地图依赖和文件冲突均不继承。每组覆盖写明确区间并至少包含一条规则或文件冲突。

用 `oc2-info` 生成时，把本图 `--mapid` 放在所有关系之前。每条关系以 `--requires`、`--compatible` 或 `--conflicts` 开始，后接 `--guid`、`--mapid` 或 `--filename`。`--relations-for` 开始一组针对当前地图包版本的完整覆盖，`--version` 限定目标插件或地图版本。`OC2_MAP_RELATIONS` 接受默认规则 JSON 数组。见[参数示例](docs/map-sources.md#34-依赖声明)。

### 正式版与测试版互斥

同一 GUID 由正式版和测试版两个仓库条目发布时，用 `prerelease` 表达两条发布线互斥，不要用版本区间代替。平台可把同号 tag 标记为预发布，单靠版本号分不出发布线。下面两段分别加在各自的 `[[mods]]` 条目下，不要放在同一个条目里。

正式版条目排斥测试版：

```toml
[[mods.relations.default.rules]]
kind = "conflicts"
guid = "com.ch3ngyz.plugin.HostUtilities"
prerelease = true
```

测试版条目排斥正式版：

```toml
[[mods.relations.default.rules]]
kind = "conflicts"
guid = "com.ch3ngyz.plugin.HostUtilities"
prerelease = false
```

MOD 源里，指向自身 GUID 的 `conflicts` / `compatible` **必须**写 `prerelease`，否则导入时会报错。正式版和测试版需要互斥时，按上例在各自对应的仓库条目中声明；实际执行以管理器的整链确认方案为准。

## 官方数据来源与整包格式

设置页的「数据来源」可选择 GitCode、Gitee、GitHub、Cloudflare、EdgeOne 或内置。管理器每次启动按已保存的地区选择起点。手动选源和网络快照仅在本次运行有效，界面显示当前实际来源。

- 中国大陆按 GitCode → Gitee → Cloudflare → EdgeOne → 内置回退。
- 国际地区按 GitHub → Cloudflare → EdgeOne → 内置回退。
- 手动选择某来源后，从该来源开始沿后备链尝试；内置直接使用随应用提供的文件。

官方文档不再逐份请求 Raw 地址。管理器获取一份源码 ZIP，在受限的只读文件集合中读取 `mods.toml`、`maps.toml`、`proxies.toml`、`network-plans.toml` 及它们引用的相对子文档。MOD、地图、代理和请求计划共用同一份不可变快照；一次成功获取的 ZIP 供这些入口复用，换来源会取消旧请求，旧请求晚到也不能覆盖新选择。Release API 与资产下载继续使用原有流程，不包含在源码包中。

Gitee 直接使用独立的原生 WebView 窗口处理站点验证。用户在该窗口完成验证并点击下载后，管理器接管原生下载，沿用浏览器中的验证会话接收源码 ZIP；GitCode 如果返回验证网页，也使用同一下载能力。普通 HTTP 下载最多等待 30 秒，网页验证与下载最多等待 120 秒；关闭验证窗口会继续尝试后备来源。原生下载使用独立临时目录，读取完成后清理，不把验证页或 HTML 当作源码包。

管理器直发的源码包请求和其他直发请求使用同一个管理器 UA，包含应用版本、系统、架构和发行渠道（`Store` 或 `Standalone`），不包含设备标识、地区或系统版本。需要网页验证时，WebView 使用系统浏览器引擎自己的 UA。

| 来源 | 官方源码 ZIP |
|---|---|
| Gitee | `https://gitee.com/ch3ngyz/Overcooked-2-MOD-Manager-Repos/repository/archive/main.zip` |
| GitHub | `https://github.com/CH3NGYZ/Overcooked-2-MOD-Manager-Repos/archive/refs/heads/main.zip` |
| GitCode | `https://raw.gitcode.com/CH3NGYZ/Overcooked-2-MOD-Manager-Repos/archive/refs/heads/main.zip` |
| Cloudflare | `https://oc2gh.ch3ng.top/CH3NGYZ/Overcooked-2-MOD-Manager-Repos/archive/refs/heads/main.zip` |
| EdgeOne | `https://oc2gh.5882778.xyz/CH3NGYZ/Overcooked-2-MOD-Manager-Repos/archive/refs/heads/main.zip` |

ZIP 中的统一仓库顶层目录会规范化为包根目录。包根必须提供四份官方入口，并应包含它们引用的全部相对文件：`mods.toml` 可通过 `[[mod_sources]]` 引用 `mods/` 等子文档，`maps.toml` 通过 `[[map_sources]]` 声明地图源，`proxies.toml` 引用各职责代理子清单，`network-plans.toml` 声明地区默认和请求计划。路径继续使用前述源文档解析规则；`./`、`../` 相对当前文档解析，不能逃出包根目录。ZIP 中的路径逃逸、重复文件、链接、超限内容或损坏数据会被拒绝，包内文件不解压到用户目录。

源码包获取、解码、四份根文件存在性或官方 MOD 根与完整网络闭包校验失败时，管理器尝试下一个来源，最终才回退到内置。通过这些检查后，包、MOD 根和网络配置一起发布；地图根与其他业务子文档随后在对应节点解析，缺失或内容错误只让该节点读取失败，不能单独请求官方 Raw 或从内置文件补齐成混合快照。内置也通过同一逻辑文件集合读取；启动下载前仍保留随应用提供的安全网络默认值，但不提前展开内置业务源树。普通自定义绝对 HTTP 仓库源保留原有读取方式，不能向进程注册全局代理或要求执行脚本。

## 代理配置建议

MOD 官方索引为 `mods.toml`，只声明仓库和子源，不提供全局代理定义。代理注册表由 `proxies.toml` 引用各职责子清单；`network-plans.toml` 定义地区默认和请求计划。这些官方文件及其相对子文档均来自当前整包快照，完整闭包验证成功后一次替换进程网络配置；不持久化远端网络快照，不读取 JS/userscript。旧 `repositories-proxies.toml` 不再是生产读取入口。

Cloudflare、EdgeOne 与其他官方来源使用同一源码包格式。官方包内文档和普通自定义源共用源解析规则。

代理子清单使用 `schema_version = 1` 和 `[[proxies]]`，条目声明 `id`、`name`、`provider`、`intent`、`access`、HTTPS `template`、`token_transport`，可选 `regions`、`description`、`enabled`。`intent` 区分 `api`、`release`、`raw`、`avatar`。请求计划按 provider/type/地区解析并允许仓库局部覆盖；API 有平台 Token 时仅在官方请求携带，当前代理请求仍匿名，声明字段不授予凭据转发权限。

模板仅替换固定占位符：`{url}`、`{url_no_scheme}`、`{github_path}`、`{url_path}`、`{owner}`、`{repo}`、`{tag}`、`{asset}`、`{branch}`、`{path}`，不执行表达式。

三平台 API 共用按 provider 分开的滑动窗口队列：任意一秒最多启动 3 个请求，超出的排队。官方、代理、分页、重试和发布相关 API 使用同一入口；文件、头像与 Raw 下载不占 API 额度。排队期间已安装 MOD/地图的仓库优先，同优先级保持先入先出。

社区自动发现目前暂停，GitHub/Gitee/GitCode 都只使用 TOML 声明的仓库；旧发现数据保留但不展示、不参与刷新。TOML 中明确声明的社区维护仓库仍然可用。

## 在管理器中添加仓库源

1. 将 `.toml` 或 `.oc2repo.toml` 文件上传到一个稳定的公开地址。
2. 用浏览器或 `curl` 确认地址返回的是 TOML 原文，而不是 HTML 页面、登录页或 JSON 错误。
3. 打开 OC2 MOD Manager 的“MOD安装”页面。
4. 打开“管理仓库源”，点击“添加仓库源”。
5. 填写仓库源昵称和 TOML 文件地址。
   新建仓库源时还要填写“仓库唯一 ID”。它只能包含字母、数字、点、短横线和下划线，且首字符必须是字母或数字，例如 `my-source-id`。
6. 点击“保存仓库源”。只有保存后，管理器才会请求仓库源文件。
7. 文件解析成功后，文件中的仓库会出现在对应的仓库源和分组中；文件中的 `[[mod_sources]]` 也会被加入并自动刷新其下级仓库源和 Release。

从软件导出仓库配置并粘贴到仓库源文件时，可以保留导出的 `source_id`，管理器会在下载时自动忽略它，并把所有仓库绑定到“仓库唯一 ID”对应的仓库源。这样同一份导出内容可以复制到不同仓库源，而不会继承旧的来源 ID。

点击右下角全量刷新时，MOD 和地图安装页都先获取官方源码包，主文档读取成功前保留上次可信卡片与下级节点。主文档成功后重建目标分支，立即展示它声明的仓库与子源标题；每份子文档解析完成后继续补入卡片并声明更下一级标题。两页共用目录组件与源状态规则，分组刷新只更新目标分支，其他分支保持原状。

自定义源和子源下载或解析失败后，错误显示在失败源分组下，分组保留刷新按钮，其他成功分支不受影响。全量刷新未能读取主文档时保留上次可信数据；主文档成功后，失败子节点只展示本轮错误，其旧卡片不混入本轮 Release 队列。官方整包获取或根与网络闭包校验失败才按所属地区或所选渠道的后备链降级；自定义源和 Release API 错误不会独立切换官方来源，也可在“数据来源”中直接选择内置。

每个域的全部 TOML 完成后才进入 Release/更新检测队列，先处理已安装绑定，再处理未安装项；结果逐条显示。`release-tags` 地图源也在 TOML 完成后读取共享仓库列表。只有右下角全量刷新绕过五分钟缓存，单卡、分组与检查更新继续使用缓存。

本地 DLL 扫描完成、每份 MOD 源 TOML 到达后，都会重新关联当前本地 MOD 与线上仓库；两路数据独立展示，重新匹配使用已有 GUID、产品信息和安装身份，不重复扫描 DLL。有效安装身份仍优先于 GUID 回退，渠道、RAW/Release 和地区规则保持一致。

`release-tags` 地图在源阶段已从 Release API 同时生成声明和版本，后续不再为每张地图重复刷新。单独刷新其中一张地图时，也读取对应 bundle 仓库的同一份五分钟缓存，并从对应 Release 重新生成版本表、依赖和说明；普通 TOML 地图继续使用自己的声明与刷新流程。

## 地图源（DIYLevel 关卡集）

地图（DIYLevel 自定义关卡集）使用**另一条独立的索引链**，不与 MOD 仓库源混用：

- 索引文件是 `maps.toml`，整个文件只放 `[[map_sources]]` 源声明；`mode` 决定这个源怎么取条目：
  - `mode = "repository"`：一个仓库一张图，条目内联在 `[map_sources.map]`，字段与老的 `[[maps]]` 完全一致，离线可用；
  - `mode = "release-tags"` 为每张地图保留一个 Release，在隐藏 `<!-- oc2-map -->` 块里写身份、可选的 `mapid`、多语名称与简介、`asset` 模板、`asset_versions`、逐关名称 `level_names` 和 `relations`。`asset_versions` 从旧到新排列，末项最新。
  - `mode = "document"`（缺省，老形态）：`url` 指向一份 `[[maps]]` 子源文档；子源 `url` 既可以是相对路径、内置资源名，也可以是 **Release 资产地址**（第三方源把自己的 `map-sources.toml` 发布在 Release 里时用这种写法：先向 API 取 size/sha256，再竞速下载并校验）；
- 绑定身份是 `author` + `level_set_name`（与 ZIP 里 `info` 的值一致，忽略大小写）；
- 卡片说明取元数据块里的 `note_i18n`（按界面语言选，缺失退回单语言 `note`，两者都没有才显示「此地图暂无说明」；`repository` / `document` 形态的条目走同一套回退）；块外面的正文是这个版本的更新日志，显示在版本详情的「提交日志」里；
- `document` 模式的条目写 `tag` 就只读那个 Release，并把里面的每个资产当成这张图的一个版本（`asset_rules` 的正则负责抽版本号）；同一份文档还可以用 `[bundle]` 统一写仓库坐标；
- 地图下载页与地图管理页都按 `group_i18n` **折叠分组，语义是作者**（与 MOD 仓库的 `group` 按职责/相似性分类不同）；`author` 是绑定键、`group_i18n` 是展示名，两者可以不同；
- 地图关系用 `relations.default.rules` 和 `relations.by_version`。`mapid` 在当前地图上显式声明，未声明的地图不能满足关系。
- 安装后会先回收同名的旧关卡集（进回收站），再写入新版本。

地图可以[按目录限制冲突 GUID](#插件关系示例)，也可[按路径和可选 SHA-256 声明普通文件冲突](#按路径声明普通文件冲突)。[地图源制作说明](docs/map-sources.md) · [Release 正文示例](examples/map-release-note.md)

### 地图源的地区与多语言说明

每个 `[[map_sources]]` 都可声明 `region` 与 `note_i18n`，三种 `mode` 使用同一规则。`region = "cn"` 只在中国大陆显示，`region = "global"` 只在国际地区显示，省略或留空则两地区显示。嵌套源与其地图条目还需满足全部父源限制；地区筛选独立于界面语言。

```toml
[[map_sources]]
id = "maps-oc2-map-bundle"
mode = "release-tags"
provider = "gitcode"
username = "CH3NGY2"
repository = "OC2-Map-Bundle"
region = "cn"
[map_sources.nickname_i18n]
zh-CN = "社区地图源 (由清雨青雪维护)"
zh-TW = "社群地圖源 (由清雨青雪維護)"
en = "Community Map Source (Maintained by QingyuQingxue)"
ko = "커뮤니티 지도 소스 (QingyuQingxue 관리)"
ja = "コミュニティマップソース (QingyuQingxue 管理)"
[map_sources.note_i18n]
zh-CN = "此为国内公益渠道, 切勿短时间下载很多张图, 很容易被封禁"
zh-TW = "此為中國大陸公益渠道，切勿短時間下載大量地圖，很容易被封禁"
en = "This is a free community-supported download channel in mainland China. Do not download many maps in a short time, as this can easily lead to a ban."
ko = "중국 본토의 무료 공익 다운로드 채널입니다. 짧은 시간에 많은 지도를 다운로드하면 쉽게 차단될 수 있으니 삼가 주세요."
ja = "中国本土の有志による無料ダウンロードチャネルです。短時間に大量のマップをダウンロードすると、簡単にアクセスを禁止される恐れがあります。"
```

MOD 的 `[[mod_sources]]` 同样支持这两个字段，例如：

```toml
[[mod_sources]]
id = "my-source"
url = "mods/child.toml"
region = "global"
[mod_sources.nickname_i18n]
zh-CN = "示例 MOD 源"
[mod_sources.note_i18n]
zh-CN = "仅在需要时下载或更新。"
```

两个安装页只展示当前源的 `note_i18n`；它与地图/MOD 卡片自己的简介互相独立。没有该字段就不显示附属说明，切换界面语言会同步选择翻译。

设置页使用统一的「数据来源」选择 GitCode、Gitee、GitHub、Cloudflare、EdgeOne 或内置。MOD、地图、代理和请求计划从实际来源的同一官方源码包读取，地区由单独的设置项决定。

## 发布前检查清单

- [ ] 文件是 UTF-8 编码的 TOML。
- [ ] 顶层至少存在一个 `[[mods]]` 或 `[[mod_sources]]`。
- [ ] 没有加入 `format`、`schema_version`、`exported_at` 等导出包字段；`[[mod_sources]]` 是仓库源文件允许使用的条目。
- [ ] 每个 MOD 仓库使用 `provider`、`username`、`repository`，用户名和仓库名与实际项目一致，且没有 `url` 字段。
- [ ] Release 模式仓库至少有一条有效的 `asset_rules`；仓库文件模式已填写有效的 `branch` 和 `file_path`。
- [ ] Release 模式的资产规则能匹配 Release 中真实存在的文件名；仓库文件模式的 `file_path` 指向分支中真实存在的文件。
- [ ] `plugin_guid`、`local_product_name`、`local_original_filename` 与 DLL 实际信息一致。
- [ ] 如有 `bundled_plugin_guids`，逐个核对包内 DLL 的实际 GUID，不包含主插件或无 GUID 的依赖 DLL。
- [ ] 用 tag 模式的地图条目：版本正则写成 `^…$` 整串锚定并带捕获组，同一 tag 内不出现两个相同版本号。
- [ ] `install_target` 是相对路径，没有绝对路径和 `..`。
- [ ] `[[mod_sources]]` 的 `id` 不重复，子源没有循环引用。
- [ ] 每个 `[[mod_sources]]` 都有只含多语言表的 `nickname_i18n`，且 `zh-CN` 非空；没有残留单语 `nickname`。
- [ ] 每个 `[[mods]]` 都有 `name_i18n`（含非空 `zh-CN`）与 `group_i18n`、`note_i18n`；没有残留单语 `name` / `group` / `note`。
- [ ] 多语言源昵称、MOD 名称、分组和简介使用固定语言键，且对应的表放在正确的条目下。
- [ ] `relations` 位于所属条目下，每条规则独占一张数组表。
- [ ] 指向自己 GUID 的 `conflicts` / `compatible` 关系都写了 `prerelease`。
- [ ] `by_version` 限定当前版本范围，组内写齐要保留的所有规则与文件冲突。
- [ ] 关系目标 `mapid` 来自目标地图的显式声明。`asset_versions` 从旧到新，末项最新。
- [ ] `location` 指向相对游戏根目录的直接父目录。旧 `file_conflicts` 中的 `filepath` 含完整文件名，`hash` 使用实际文件的 SHA-256。
- [ ] 需要按地区显示时，为仓库源或仓库填写 `region = "cn"` 或 `region = "global"`；省略表示所有地区，仓库和所属源的限制必须同时满足。
- [ ] 相对路径对应当前仓库和分支中的实际文件，完整直链返回 TOML 原文。
- [ ] Release 模式的 `channel` 符合预期，省略时为 `all`；填写了 `version_regex` 时，正则能匹配预期的本地版本。
- [ ] 仓库文件模式已填写准确的本地识别字段，并知晓该模式不支持 Release 更新检测。
- [ ] `max_release_count` 在 1 到 100 之间，省略时使用 10。
- [ ] 简介中的 Markdown 使用三引号保存多行内容。
- [ ] URL 不包含 Token、密码或 Cookie。
- [ ] 用浏览器确认远程文件可以直接返回原始 TOML。
