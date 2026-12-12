<p align="center"><b>中文</b> · <a href="README.en.md">English</a></p>

<p align="center">
  <a href=".github/assets/starlock.svg">
    <img src=".github/assets/starlock.svg" width="128" height="128" alt="星锁 StarLock Logo" />
  </a>
</p>

# 星锁 · StarLock

面向网站与 Web 应用的人机验证服务，提供托管前端组件、服务端验证接口和站点配置。当前支持数字、字符、算术、直线拼图、曲线拼图、圆环旋转、文字点选、语义九宫格与 GIF 字母九种题型，可用于注册、登录、发送验证码、评论和敏感操作。

产品方向参考 Google reCAPTCHA、Cloudflare Turnstile 与 hCaptcha，核心理念是 **“少让真人做题，做题就做 AI 最难解的题”**：先以风险判断和无感校验放行绝大多数真实用户，再对可疑流量按场景下发抗多模态 AI 的交互挑战。项目独立实现，不承诺与第三方产品的协议或安全能力等价。

> **开源版与 StarLock Pro / Cloud**：本仓库提供完整的 MIT 开源核心、九种基础题型与自托管能力；星锁云托管会员版（StarLock Pro / Cloud）在保持验证协议 100% 兼容的前提下，进一步提供 Managed 无感智能分流、自适应工作量证明（PoW）、私有动态对抗图、微轨迹行为风控，以及参照物朝向对齐、动态帧间规律、拖拽归位、条件点选和无障碍语音等增强能力。

**两把 Key 接入**：开通托管模式后，网页使用公开 `site_key` 加载星锁组件，业务后端使用 `site_secret` 复核一次性凭证，无需另写创建会话的业务接口。需要绑定用户会话或操作时，仍可选用原有业务绑定模式。[快速接入](docs/integration.md#两把-key-快速接入)

**提交时触发**：网页可以不显示验证码按钮，在提交时执行；服务端返回题目才弹出。业务绑定模式还可按规则为近期已验证的同一会话免弹题一次。[无感接入](docs/integration.md#提交时触发与免弹题)

> 当前版本：`0.8.0` 本地开发版。Python + FastAPI + Redis 提供验证 API，托管 `api.js` 提供圆环旋转、直线滑块、曲线滑块、文字顺序点选、语义九宫格、数字、字符、算术与 GIF 字母九种验证界面。滑块支持独立贝塞尔速度缓动、同步旋转、四种图形及多缺口干扰；Vue 3 与 React 组件通过加载器复用同一份远程 SDK。已实现按站点来源授权的跨源挑战接口，保留业务后端创建会话与复核凭证的流程。文字点选和静态语义九宫格已实现；支持提交时触发和规则式免弹题；多轮换图与行为评分待开发。已提供 Pages 静态交互 demo，演示在浏览器内判定。正式验证 API、npm 包与 CDN 仍在后续部署范围。

[在线试玩](https://stardreamtech.github.io/projects/starlock/demo/) · [项目介绍](https://stardreamtech.github.io/projects/starlock/) · [接入指南](docs/integration.md) · [Vue 示例](docs/examples/VueIntegration.vue) · [React 示例](docs/examples/ReactIntegration.tsx) · [Python / Go SDK](docs/server-sdks.md) · [验证记录](docs/verification.md)

## 在线试玩

打开 [已发布的验证码交互 demo](https://stardreamtech.github.io/projects/starlock/demo/)，默认进入圆环旋转题。点击题型即可在紧凑弹窗中切换，支持换题、输入、拖动和键盘微调。演示复用项目的验证码界面与客户端，在浏览器内判定公开样题。业务接入时由后端创建会话、校验答案和复核凭证。

静态 demo 的源码在 `examples/static-demo/`，`npm run dev:demo` 可以独立启动，本地版含 GIF 字母题。构建与发布方式见 [demo 说明](examples/static-demo/README.md)。

## 本地运行

需要 Python 3.12、Node.js 22.12+ 或较新的 LTS、npm、uv，以及 Docker（或自行提供 Redis 7+）。从本项目根目录执行：

```bash
uv venv --python 3.12 .venv
uv pip sync --python .venv/bin/python server/requirements.lock
npm ci
docker compose up -d redis
env STARLOCK_DEBUG=1 .venv/bin/python server/cli.py init-db
env STARLOCK_DEBUG=1 STARLOCK_DEMO=1 .venv/bin/uvicorn --app-dir server main:create_app --factory --host 127.0.0.1 --port 8018 --no-proxy-headers
```

在另一个终端运行：

```bash
npm run dev
```

打开 [本地演示](http://127.0.0.1:5178/)，默认选中圆环旋转；点击题型或验证卡，即在弹窗中打开。首页主视觉不自动弹出，直接进入 `#experience` 时自动展开默认题。拖动或输入答案完成挑战后，官网会自动调用演示业务后端复核，显示完成状态。无需点击“开始验证”或另行提交。页面不会展示答案或站点密钥。上述本地地址指启动项目服务的电脑。

`npm run dev` 会先构建托管脚本。另开终端运行 `npm run dev:hosted`，可访问 [独立网页接入示例](http://127.0.0.1:5179/)：页面从 `8018` 加载脚本并跨源请求挑战，接入页面本身不打包 Vue 或验证码界面。React 示例位于 [react.html](http://127.0.0.1:5179/react.html)，同样使用真实后端完成会话和凭证复核。修改托管组件后需重新运行 `npm run build:sdk` 并刷新页面。

Redis 默认仅监听 `127.0.0.1:6391`；服务端默认使用该地址的 DB 0。测试用随机命名空间，不清空已有 Redis 数据。停止 Redis 可执行 `docker compose stop redis`，前后端进程可分别用 `Ctrl+C` 停止。

```bash
uv pip sync --python .venv/bin/python server/requirements-dev.lock
env PYTHONPATH=server .venv/bin/python -m unittest discover -s server/verification/tests -v
npm test
npm run build
```

本地配置使用已公开的开发用 HMAC key，仅在显式 `STARLOCK_DEBUG=1` 时启用。非开发模式必须从环境提供 `STARLOCK_SECRET_KEY`，不能使用公开开发值。`STARLOCK_DEMO=1` 只在 DEBUG 模式下注册 `/demo/*`；正式接入不能使用这个演示业务后端。开发模式下可打开 [API 文档](http://127.0.0.1:8018/docs)，非开发模式关闭交互文档与 OpenAPI 路由。

官网采用星锁专用紫色锁形 Logo、深紫与雾白品牌视觉、完整锁体场景和无衬线排版，进阶题型与基础题型分组展示。快速切换只显示最后选择；开发演示会串行处理会话与复核请求，避免同一页面的上下文 cookie 被旧响应覆盖。SDK 对外仍通过成功回调交还 token，不会替接入方自动提交真实业务。

官网构建包含静态预渲染，初始 HTML 提供产品正文、接入说明与文档链接。公开项目介绍发布在星梦科技 Pages，提供规范链接、组织与项目结构化资料、站点地图和文档索引。[星锁项目介绍](https://stardreamtech.github.io/projects/starlock/)

独立官网正式域名确定后，在构建时设置 `STARLOCK_PUBLIC_URL` 为 HTTPS 根地址，构建会生成 canonical、分享地址、robots.txt 和 sitemap.xml。未指定时保留本地预览的 `noindex`，以便正式地址确定后再建立独立官网索引。

```bash
STARLOCK_PUBLIC_URL=https://verify.example.com/ npm run build
```

上面的域名是配置示例。搜索收录与 AI 引用的实际表现需要在发布后观察。

官网开发环境由 Vite 将 `/sdk`、`/v1`、`/demo` 转发给 FastAPI，独立网页示例只代理演示业务接口，挑战接口跨源直连。SQLite 继续保存本地站点数据，兼容既有 PBKDF2 密钥记录。完整站点控制台、生产数据库部署、TLS/网关、密钥轮换接口、容量与识别效果评估尚未完成。[模块和接入说明](docs/implementation.md) 记录了当前限制与扩展顺序。

### 项目网站与前端接入

项目网站包含产品介绍、在线体验、开发文档，后续再加入站点控制台。现有 `examples/playground` 是官网的本地第一版，已经包含品牌首页、真实验证体验和开发接入区；它可以构建为静态文件，在线体验仍需要后端服务。正式域名、独立文档路由和控制台尚未上线。

推荐以 **托管脚本 + 独立验证 API** 交付，Vue 与 React 包负责加载、挂载和回调。挑战界面统一在我们的托管脚本中更新，接入方页面不需要打包验证界面。API 不在每次验证时生成 JavaScript。

- 普通网页加载 `/sdk/v1/api.js` 后调用 `window.StarLock.render(container, options)`。脚本包含 Vue 运行时，宿主无需安装 Vue；使用 Shadow DOM 隔离样式。
- Vue 3 使用 `@starlock/vue`，React 18/19 使用 `@starlock/react`，两者均可配置 `sdkUrl` 并复用同一份远程脚本。npm 包仍为私有工作区源码，尚不能直接从 npm 安装。
- 托管组件默认以弹窗展示，页面只放一张紧凑验证卡，挑战挂在 body 下的独立 Shadow DOM 和顶层 dialog 中，不挤动业务表单。`displayMode: 'inline'` 可保留旧版嵌入方式。
- 托管组件的 `apiBase` 默认来自脚本地址；脚本与 API 分别部署时显式覆盖。`apiBase: ''` 则使用宿主同源 `/v1/*`，`'/starlock'` 可配合去除前缀的同源网关。
- 跨源挑战请求按启用站点的精确 Origin 授权；预检只允许 POST 和 Content-Type，不携带 cookie，也不开放后端认证接口。正式外部地址使用 HTTPS，内部 `8018` 端口由网关转发。
- `site_key` 可以公开；`site_secret` 只存在接入方后端。前端拿到 token 后仍须由自己的后端调用 `/v1/siteverify`。

[官网规划与完整接入指南](docs/integration.md) 包含组件示例、地址约定、部署边界和后续交付顺序。

### Python 与 Go 业务后端接入

已提供 Python 同步 SDK 和 Go SDK，分别位于 `sdks/python` 与 `sdks/go`。两者使用标准库，封装会话创建、九种题型参数、一次性凭证复核、超时及类型化错误，Go 接受 context 并支持并发复用。

Python 从本仓库安装。

```bash
pip install ./sdks/python
```

Go 从源码分支安装。

```bash
go get github.com/StarDreamTech/starlock/sdks/go@main
```

业务后端保存动作与上下文，创建会话后将票据交给 HTML、Vue 或 React 组件；前端完成后由业务后端复核 token 再执行业务。验证服务当前采用 FastAPI，业务接入可以使用 Python、Go 或其他 HTTP 客户端。PyPI 与 Go 版本标签尚未发布。[Python / Go 完整指南](docs/server-sdks.md)

### React 快速接入

仓库中的 `@starlock/react` 支持 React 18.2+ 与 React 19。取得业务后端创建的 `session` 后挂载组件，`submitBusiness` 代表自己的业务提交函数。下面的示例域名需要替换为实际托管地址。

```tsx
import { StarLock } from '@starlock/react'

<StarLock
  siteKey={session.site_key}
  sessionTicket={session.session_ticket}
  sdkUrl="https://verify.example.com/sdk/v1/api.js"
  displayMode="popup"
  onSuccess={({ token }) => submitBusiness(token)}
/>
```

组件支持 `onSuccess`、`onExpire`、`onError` 和 `onClose`，ref 提供 `open()`、`close()`、`refresh()`。更换票据或卸载组件会清理旧实例，更新回调函数保留当前挑战；StrictMode 和 SSR 加载占位已有检查。

当前 React 与 Vue 包均为工作区源码。运行 `npm run dev:hosted` 后，可打开 [React 接入示例](http://127.0.0.1:5179/react.html) 完成真实的挑战与后端复核。[完整 React 示例与配置](docs/integration.md#react-接入) 说明了客户端边界、加载重试和回调处理。

### 当前品牌素材

- [星锁项目 Logo · SVG](assets/brand/starlock.svg)
- [星锁项目 Logo · PNG](assets/brand/starlock.png)
- [宽幅玻璃锁体主视觉](assets/brand/starlock-hero-v2.png)
- [首页设计与生成提示词](docs/home-design.md)

页头、favicon、验证码与独立接入示例统一使用项目专用紫色锁形标识。原图来源与早期插画见 [品牌规范与素材记录](docs/brand-assets.md)。

## 1. 产品定位

星锁交付的是一套验证服务，而不只是验证码图片或交互动画：

- **前端组件**：负责挑战展示、真实用户交互、结果回调和异常恢复，支持桌面与触屏。
- **验证后端**：负责出题、答案保存、风险判断、挑战校验和一次性凭证签发。
- **服务端复核接口**：由接入方后端调用，确认凭证属于正确的站点、业务动作及本次业务上下文，再执行业务。
- **站点管理**：配置站点、允许域名、密钥、验证策略及基础统计；先提供最小管理能力，再扩展控制台。

核心原则：低风险尽量少打扰，风险升高时增加交互；最终是否放行业务，由接入方服务端根据验证结果决定。验证码不是身份认证，也不能替代登录、权限、业务限流或交易校验。

## 2. 验证类型与优先级

| 类型标识 | 用户交互与能力 | 开发顺序 | 当前状态 |
| --- | --- | --- | --- |
| `text` | 输入图片中的字母数字字符 | 第一阶段 | 已实现，基于旧生成逻辑独立整理 |
| `digits` | 输入图片中的纯数字 | 第一阶段 | 已实现，新增独立类型标识 |
| `arithmetic` | 输入图片中算式的结果 | 第一阶段 | 已实现，不使用 `eval` |
| `color_text` | 根据颜色与题目输入对应字符 | 第一阶段可选 | 旧项目已有生成器，需补充非颜色依赖的替代方式 |
| `duplicate_text` | 找出符合题意的重复字符 | 第一阶段可选 | 旧项目已有生成器，需验证题目与答案唯一性 |
| `rotate` | 拖动旋转内圈，使其与固定外圈图案对齐 | 第二阶段 | 已实现，贝塞尔旋转速度与模糊交界 |
| `slider` | 图形沿直线变速、旋转，到唯一匹配的缺口处贴合 | 第二阶段 | 已实现，贝塞尔速度缓动、四种图形和多缺口 |
| `bezier_slider` | 图形沿三次贝塞尔路径变速、旋转 | 第二阶段 | 已实现，空间与速度曲线独立，校验位置和角度 |
| `text_click` | 按提示顺序点选三个指定汉字 | 第三阶段 | 已实现，缩放坐标还原、顺序校验与撤销 |
| `semantic_grid` | 根据问题含义选择九张图片中的全部正确项 | 第三阶段 | 已实现，静态九宫格、随机标识与集合校验 |
| `gif_letters` | 四个固定位置，每帧显示三个字母，按从左到右输入 | 扩展 | 已实现，支持重播，按站点启用 |
| `invisible` | 后台进行风险判断，必要时展示交互挑战 | 第四阶段 | 待开发，先规则判断，再考虑模型 |
| `behavior` | 按场景组合拖动、排序、旋转等交互与行为信号 | 后续扩展 | 按实际需求加入，不一次性实现所有题型 |

“无感”是一种触发与升级策略，可以升级到滑块、点选或九宫格。它不表示所有请求都能免交互，也不表示单凭鼠标轨迹就能可靠识别人类。

## 3. 统一验证流程

接入方配置允许使用的题型，星锁服务端结合策略决定本次挑战。浏览器传入的题型偏好不能降低服务端要求的验证强度。

```mermaid
sequenceDiagram
    participant U as 用户 / 前端组件
    participant B as 接入方后端
    participant S as 星锁服务
    U->>B: 请求本次业务的验证会话
    B->>S: 使用站点密钥创建会话，绑定 action 与 context_id
    S-->>B: 短期 session_ticket
    B-->>U: site_key 与 session_ticket
    U->>S: 初始化验证，提交最小必要信号
    alt 策略允许无感通过
        S-->>U: 一次性 verification_token
    else 需要交互挑战
        S-->>U: challenge_id、题面、公开渲染参数
        U->>S: 提交答案与原始交互摘要
        S-->>U: 通过后签发 verification_token
    else 拒绝或稍后重试
        S-->>U: 拒绝原因类别或重试提示
    end
    opt 取得通过凭证
        U->>B: 提交业务请求与 verification_token
        B->>S: siteverify，附预期 action 与 context_id
        S->>S: 校验绑定关系、有效期，并原子消费凭证
        S-->>B: 验证结果及绑定信息
        B-->>U: 根据复核结果处理业务
    end
```

- `site_key` 是可公开的站点标识；`site_secret` 只保存在接入方后端。
- `action` 标识业务用途，如 `register`、`login`、`send_email_code`；允许的动作由站点策略控制。
- `context_id` 是接入方后端为本次操作生成并保存的随机标识，与业务会话及必要的请求内容绑定；不能直接信任客户端自行声明的值。
- `session_ticket` 用于启动短期验证会话，绑定站点、动作和上下文；它不是通过凭证。
- `verification_token` 是挑战通过或无感策略通过后得到的一次性凭证；前端的成功回调只说明取得凭证，业务仍需服务端复核。
- 刷新题目时关闭旧挑战；失败重试受次数与频率限制。过期或刷新后，旧答案、旧轨迹不能用于新挑战。

会话按 `created → active → passed → consumed` 转换，也可以进入 `expired` 或 `closed`。同一会话最多签发一个通过凭证，签发后不再接受出题或答案提交；需要重新验证时创建新会话。凭证采用至少 256 位安全随机的不透明字符串，Redis 保存其摘要、绑定信息与状态。

会话创建接口应复用接入方已有的会话保护与限流，避免成为无限出票入口。首版以此流程建立可信的业务绑定，后续再评估是否提供面向低风险场景的公开初始化简化模式。

## 4. 从 StarDream 迁移

### 已核实的来源

参考的本地仓库为 `StarDream` 与 `StarDream-frontend`。以下是迁移来源路径；星锁已经在 `server/verification/generators.py` 中整理了独立的字符、算术和干扰图形逻辑，不依赖旧项目运行。

| 来源文件 | 已有内容 | 迁移方式 |
| --- | --- | --- |
| `StarDream/StarDreamCaptcha/captchas.py` | Pillow 图片生成、字体加载、干扰线与圆弧；四种题型 | 提取为独立生成器，移除对 StarDream 全局 settings 的直接依赖 |
| `StarDream/StarDreamCaptcha/models.py` | 邮箱关联的答案、创建时间、已验证标记；有效期为 5 分钟 | 参考生命周期，改为以站点、会话、challenge_id 绑定的短期挑战 |
| `StarDream/StarDreamCaptcha/views.py` | 随机出题、图片编码、答案校验、展示与测试接口 | 保留生成能力；按统一协议重新封装，拆除注册与发送邮件耦合 |
| `StarDream/StarDreamCaptcha/urls.py` | Django REST Framework 路由 | 作为旧接口盘点，不直接作为星锁公开协议 |
| `StarDream-frontend/src/views/app/StardreamCaptcha.vue` | Vue 3 + Vuetify 的类型选择、图片和答案展示页 | 参考展示方式，拆成验证组件与内部演示页 |

旧类型映射：`alpha_numeric → text`、`arithmetic → arithmetic`、`color_letter → color_text`、`duplicate_color → duplicate_text`。当前额外提供 `digits`，颜色与重复字符题暂未迁入。

### 已处理与待处理的迁移事项

1. **隔离演示与正式接口**：旧 `captcha_api` 返回 `text` 与 `answer`，演示页也直接显示它们；正式服务只返回题面与渲染参数。内部调试若需展示答案，应使用受控的开发模式，生产环境不可开启。
2. **解耦业务**：旧校验流程依赖邮箱、注册状态及邮件发送。星锁只提供人机验证结果，发送邮件、短信和注册由接入方自行处理。
3. **补齐生命周期**：用随机 `challenge_id` 识别题目，设置到期时间、尝试上限和原子状态转换；旧代码先检查再保存的方式不能直接当作并发下的一次性保证。
4. **保护答案**：删除旧流程中的答案打印和包含答案的对象展示；低熵字符答案使用带服务端密钥的 HMAC 校验材料，不使用可离线枚举的普通哈希。原始文本和答案不进入公开响应或常规日志。
5. **区分随机用途**：会话、挑战标识、凭证及答案生成使用安全随机源；纯视觉噪声可继续使用普通随机。算术结果用明确运算计算，迁移时去掉现有 `eval`。
6. **检查生成质量**：补充字体分发许可与缺失字体处理、字符裁切、颜色对比度、算式可读性和答案唯一性检查。颜色题必须提供替代路径。

当前已去掉旧注册、邮箱、答案展示与全局 settings 耦合，使用安全随机、HMAC 答案材料和 Redis 原子状态变更。字符题、算术题、GIF 字母和文字点选都使用随服务端分发的 Noto Sans SC（SIL OFL 1.1），并叠加干扰线和弧线；颜色类题目留待后续。旧仓库未修改。

## 5. 建议技术方案与模块边界

按已确认的选型 A，验证服务使用 FastAPI + Pydantic + Uvicorn，图片使用 Pillow，短期状态使用 Redis。生成器和验证状态机独立于 Web 框架；现有 Django/DRF 运行代码与依赖已经移除，旧 StarDream 仅作为迁移来源记录。

| 层次 | 建议方案 | 职责 |
| --- | --- | --- |
| 浏览器 SDK | TypeScript + 独立样式作用域 | 初始化、挑战渲染、输入采集、回调、销毁与重新验证 |
| 框架组件 | Vue 3 与 React 18/19 封装 | 共用托管 SDK，处理框架生命周期 |
| 验证 API | FastAPI + Pydantic + Uvicorn | 会话、出题、校验、凭证、请求校验与开发 API 文档 |
| 图像生成 | Pillow | 字符图、拼图资产及题面组合 |
| 短期状态 | Redis | 会话、挑战、凭证、尝试计数、限流及原子消费 |
| 持久数据 | 当前使用标准库 sqlite3；部署数据库另行选择 | 保留已有站点表与密钥派生值；租户、策略版本和聚合统计待实现 |
| 图片素材 | 开发期本地目录，部署后按需接对象存储 | 保存来源清晰的基础素材；挑战资产按有效期清理 |

先以一个后端服务和一个 SDK 完成闭环。复杂评分模型、独立风控集群、其他框架封装和多地域部署，在有实际需求与数据后再扩展。

当前模块目录：

```text
server/main.py          FastAPI 应用工厂入口
server/cli.py           站点表初始化、创建与禁用命令
server/config/          独立运行配置
server/verification/    生成器、站点、挑战与凭证服务、API、受控演示和测试
packages/core/          无框架依赖的 TypeScript 客户端与生命周期测试
packages/browser/       托管组件、Shadow DOM 挂载、远程脚本加载器与 IIFE 构建
packages/vue/           托管 SDK 的 Vue 3 加载封装
packages/react/         托管 SDK 的 React 18/19 加载封装
examples/playground/    星梦品牌演示页与 Vite 同源代理
examples/hosted/        无框架的独立网页跨源接入示例
assets/brand/           标准星锁 Logo 与官网品牌插画
assets/rotation/        原有三张品牌旋转素材
server/assets/          新增二十张系统素材、图集清单与管理页面
docs/                   模块边界、接入、品牌提示词与验证记录
```

## 6. 当前 API 与后续协议

下列四个 API 已实现。默认 `/v1/challenges` 返回 `decision: challenge`，支持上表九种已实现题型；业务绑定模式显式启用分流并命中近期复核资格时才会返回 `pass`。浏览器不能降低题型强度。[当前调用示例](docs/implementation.md) 可用于本地接入。

### API

| 方法与路径 | 调用方 | 输入与结果 |
| --- | --- | --- |
| `POST /v1/sessions` | 接入方后端，携带站点密钥 | 创建绑定 `action`、`context_id` 的会话，返回 `session_ticket` |
| `POST /v1/challenges` | 浏览器 SDK | 提交 `site_key`、会话票据，默认返回 `challenge`，规则允许时返回 `pass` 和一次性凭证 |
| `POST /v1/hosted/sessions` | 浏览器 SDK | 仅凭公开 `site_key` 为已启用托管的站点创建票据，检查浏览器来源 |
| `POST /v1/hosted/siteverify` | 业务后端 | 用站点密钥核验并消费托管 token，不要求业务上下文 |
| `POST /v1/challenges/{challenge_id}/verify` | 浏览器 SDK | 携带同会话票据，提交本题答案与交互数据，成功时签发一次性凭证 |
| `POST /v1/siteverify` | 接入方后端，携带站点密钥 | 校验并消费凭证，核对服务端提供的预期动作与上下文 |

创建新的挑战时可携带 `replace_challenge_id`，由服务端检查归属并关闭同会话的旧挑战。初版约束一个会话同时只有一个有效挑战；超时后创建新会话。

当前贝塞尔挑战的结构示例（示例标识，两个 PNG 的 Base64 内容已省略；不是可直接提交的题目）：

```json
{
  "decision": "challenge",
  "challenge_id": "ch_example",
  "challenge_type": "bezier_slider",
  "expires_in": 120,
  "payload": {
    "instruction": "拖动滑块，让图形的位置与角度同时贴合缺口",
    "image": "data:image/png;base64,<题面PNG>",
    "image_width": 320,
    "image_height": 180,
    "piece_image": "data:image/png;base64,<透明拼图PNG>",
    "piece_width": 64,
    "piece_height": 64,
    "path": {
      "kind": "cubic_bezier",
      "control_points": [{"x": 8, "y": 80}, {"x": 90, "y": 12}, {"x": 180, "y": 105}, {"x": 248, "y": 55}]
    },
    "motion": {
      "easing": {"kind": "cubic_bezier", "control_points": [{"x": 0.42, "y": 0}, {"x": 0.58, "y": 1}]},
      "rotation": {"start_degrees": -80, "end_degrees": 60}
    }
  }
}
```

`image` 与 `piece_image` 是每题生成的 PNG data URL。`path` 控制点使用原图像素坐标，表示旋转前图块左上角位置；直线题的 `path.kind` 为 `linear`，有两个控制点。`motion.easing` 使用单位方形中的两个控制点，端点固定为 `(0,0)` 和 `(1,1)`；`rotation` 描述沿途角度，正数为顺时针。公开题面不包含正确进度、目标缺口标识、目标位置/角度或容差，多个缺口仅绘制在图片中。

校验请求沿用 `site_key`、`session_ticket`，文本题的 `answer` 是字符串；滑块题的 `answer` 为 `{ "progress": 0.62 }`，这里提交的是手柄原始进度，必须在 `[0,1]` 内，不能提交缓动后的进度，以免后端重复缓动。此处 `0.62` 仅为示例；不接受客户端覆盖目标、路径、速度曲线、角度或容差。

复核成功响应示例：

```json
{
  "success": true,
  "site_key": "site_demo",
  "action": "register",
  "context_id": "ctx_demo_001",
  "hostname": "app.example.com",
  "challenge_type": "bezier_slider",
  "verified_at": "2026-11-14T08:00:00Z"
}
```

`hostname` 应来自站点配置与服务端会话绑定，结合浏览器来源检查使用；不能把浏览器任意上报的字符串当作来源证明。`siteverify` 在消费前校验所有绑定，跨站点、跨动作或上下文不匹配均拒绝。

错误响应统一采用 `error_code`、适合用户展示的 `message`、`request_id`；区分 `CHALLENGE_EXPIRED`、`ANSWER_INVALID`、`ATTEMPTS_EXCEEDED`、`TOKEN_USED`、`TOKEN_INVALID`、`CONTEXT_MISMATCH` 和 `RATE_LIMITED`。公开响应不暴露内部风控规则；限流时返回重试提示。未来开放评分时，须定义分数方向、版本和校准口径。

### 当前 SDK

- 托管入口：`window.StarLock.render(container, { siteKey, sessionTicket, apiBase?, onSuccess?, onExpire?, onError? })`，返回 `getResponse()`、`open()`、`close()`、`refresh()`、`reset(sessionTicket?)`、`destroy()`。同一容器只能挂载一次，销毁后可重新挂载。
- Vue / React 配置：`siteKey`、`sessionTicket`、可选 `sdkUrl`、`apiBase`、CSP `nonce`、`displayMode` 和 `autoOpen`。同页共享一次脚本加载，加载失败可重新加载；语言配置尚未实现。
- TypeScript 核心：`StarLockClient.initialize()`、`refresh()`、`verify(answer)`、`reset(sessionTicket?)`、`subscribe(listener)`、`destroy()`；当前核心负责状态与请求，渲染由 Vue 组件承担。
- 核心回调：`onSuccess({ token, expiresIn })`、`onExpire()`；错误通过订阅状态中的 `errorCode`、`message` 读取。Vue 组件发出对应事件，React 使用 `onSuccess`、`onExpire`、`onError` 和 `onClose` 属性，ref 提供 `open()`、`close()`、`refresh()`。
- 组件状态：`idle → loading → ready → verifying → success`；另处理 `error`、`expired` 与 `destroyed`，重复操作不产生多次业务提交。
- `reset(sessionTicket?)`：传新票据时重新初始化；不传时刷新活跃会话的题目。会话已通过或过期时，接入方后端必须创建新会话。`destroy()` 取消请求并清理订阅与计时器。服务端关闭会话的管理接口尚未实现，销毁组件不会撤销已经签发的凭证。

## 7. 直线与贝塞尔滑块（已实现）

### 交互与坐标

后端按题随机生成星空题面。用户水平拖动手柄，图形沿直线或三次贝塞尔空间路径移动，同时按独立的贝塞尔缓动变化速度并旋转。每题使用拼图、五角星、正方形或长方形，有 2–3 个缺口，其中只有一个位置与角度能够同时贴合。鼠标或触摸松开后提交；键盘通过方向键微调、PageUp/PageDown 大步调整、Home/End 跳到端点，再用回车或空格确认。

```text
u = clamp(按下时进度 + 指针水平位移 / (轨道宽度 - 手柄宽度), 0, 1)
速度缓动：求 E_x(s) = u，得到 t = E_y(s)
直线位置：P(t) = (1-t)·P0 + t·P1
曲线位置：B(t) = (1-t)^3·P0 + 3(1-t)^2·t·P1 + 3(1-t)·t^2·P2 + t^3·P3
旋转角度：angle = start_degrees + t·(end_degrees - start_degrees)
```

- **路径与速度独立**：`slider` 空间轨迹始终是直线，匀速拖动手柄时，图形按缓动曲线加减速；`bezier_slider` 使用曲线空间路径，也使用独立速度缓动。这里是拖动进度到运动进度的映射，用户停下时图形也停下，不在松手后自动滑向答案。
- **缓动语义**：与 CSS `cubic-bezier(x1,y1,x2,y2)` 一致，先反解 x，再计算 y。当前三组缓动为先慢后快、先快后慢和两端慢中间快；控制点限定在 `[0,1]` 且单调，防止超调。前后端使用同一份 [数学样例](fixtures/slider-motion.json) 核对。
- **旋转与尺寸**：基准图为 `320 × 180`，图块透明画布为 `64 × 64`，围绕画布中心旋转。图形保留旋转留白；4 倍采样后缩小，减少斜边锯齿。路径控制点与整条路径处于可移动区域，旋转后的可见图形也不裁切。
- **随机约束**：手柄目标限制为 35%–85%；起点到目标的原图直线距离限制为 96–204 像素。画布边缘保留至少 8 像素，缺口与起始图块的包围盒保持至少 10 像素间隔。只从满足条件的有限候选集中选择，排除过短、过远、越界或重叠布局。
- **干扰项**：至少一个干扰孔位于可达路径上，但角度不匹配；空间允许时再增加不同形状的干扰孔。缺口使用相同样式，公开参数不标记正确孔位。
- **缩放**：显示保持纵横比，图块位置用 `(x/W × 100%, y/H × 100%)` 定位，尺寸也按原图比例缩放，再应用旋转。浏览器缩放和 DPR 不额外乘到指针坐标上。
- 手柄保留按下位置的偏移，使用 Pointer Events 与指针捕获，触摸禁用手柄区域的滚动手势。拖动中布局尺寸变化会取消本次拖动；取消、多指干扰和销毁不会提交。
- Vue 更新拼图位置，不自动补全答案或伪造轨迹。错误答案恢复起点，换题生成新题；超时或次数用完禁用操作，用户可换题或重建会话。
- 两张图片加载完成后才允许操作，加载失败显示换题提示。键盘能操作滑块，但视觉题面的完整非视觉替代方式仍待实现。

### 服务端校验

服务端在 Redis 内保存随机目标位置、目标角度、`4` 原图像素的位置容差和 `5°` 角度容差，不把它们下发。前端只提交手柄最终进度，后端使用保存的缓动、路径与旋转重新计算位置和角度，二者都满足才通过。角度比较考虑图形自身对称周期：五角星 `72°`、正方形 `90°`、长方形 `180°`，拼图按 `360°`。会话绑定、到期、三次尝试限制、换题失效、原子签发及一次性复核继续复用。

当前完成位置、角度挑战与生命周期，尚未采集、评分或训练行为轨迹；不能据此宣称能够识别真实用户、抵御图像识别或达到第三方服务的风控效果。后续行为模块会另行定义输入信号、数据上限与评估方法。

升级时同时部署后端与 `0.8.0` SDK，并刷新缓存；旧 `0.4` SDK 不理解速度与旋转，`0.5` SDK 不支持新圆环题。新 SDK 和后端仍能处理已有的无 `motion`、无角度答案材料的旧挑战，按匀速和零旋转计算。

现有站点不会自动扩大题型授权。按需要明确更新（将 `site_example` 替换为自己的公开站点标识，列表会覆盖原授权）：

```bash
env STARLOCK_DEBUG=1 .venv/bin/python server/cli.py set-site-types site_example --challenge-type text --challenge-type digits --challenge-type arithmetic --challenge-type slider --challenge-type bezier_slider --challenge-type rotate --challenge-type text_click --challenge-type semantic_grid --challenge-type gif_letters
```

不显式配置时，新建站点仍允许原有八种题型。可通过 `create-site` 或上述命令启用 GIF 字母题；已有站点保留原授权。

### 圆环旋转（`rotate`）

圆环题使用同一套会话、进度答案与凭证协议。题面为 `256 × 256` 的外圈 PNG 和内圈 PNG，`piece_width/height` 与原图相同；外圈固定，内圈绕中心旋转。正确校正角度随机为 `75°–285°`，预先反向旋进内圈图片，不在 JSON 中发送。

`motion.rotation` 为 `0° → 360°`，独立贝塞尔缓动把手柄原始进度映射到显示角度；后端按相同缓动重算，再以 `5°` 容差比较圆周角距离。内圈不会自动吸附正确角度。

图片支持两种来源，由业务后端在 `POST /v1/sessions` 中配置 `rotation_source`，仅适用于 `challenge_type: "rotate"`：

- **`preset`（默认）**：从后台默认图片集随机选取（出厂为 23 张、5 套系统图集，支持自定义上传），包含星锁紫色锁体、四角星锁孔与星轨。每题先随机旋转整幅图，再独立生成内圈校正角度；完成验证是对齐两层图案，不要求锁体朝上。
- **`procedural`**：保留原有的随机几何图案，逐题生成配色和穿越交界的不对称色带。

刷新继续使用会话绑定的来源；浏览器的挑战接口不接受修改来源。官网、普通网页与 React 示例提供两种来源的体验入口，前端 SDK 的接入参数不变。[素材原图、来源与提示词](docs/rotation-assets.md)。素材可能随源码公开，图库扩容不代表已经证明抗识别效果。

**图片集管理已实现**：[本地后台](http://127.0.0.1:8018/admin) 支持系统/自定义图集、新建与改名、批量上传、去重、整套与单图启停、默认图库选择。业务后端可用 `image_set_id` 给旋转题和两种滑块指定图库；前端 SDK 接口不变。上传限制、管理认证、备份和调用示例见 [图片集指南](docs/image-sets.md)。本版是服务运营者后台，客户账号与多租户站点控制台仍待实现。

交界只在约 10 像素宽的局部带状区域做轻度模糊，内圈边缘羽化，外圈留 3 像素重叠避免白缝；没有把整图模糊。当前强度为本地体验基线，尚未做真人完成率或识别难度的标定。

新站点默认包含 `rotate`；旧站点需用上面的完整题型清单显式开启。本地演示站点已开启。官网默认展示该题，普通网页、Vue 和 React 组件均自动识别题面，无须额外前端属性。

## 8. 文字点选、语义九宫格与 GIF 字母（已实现）

### 文字顺序点选（`text_click`）

题面为 `300 × 180` PNG，包含六个互不重复的汉字，提示要求依次点击其中三个。汉字位置、颜色与小角度旋转逐题变化。SDK 显示编号标记，支持移除、撤销、清空与方向键/回车操作。

前端按实际显示尺寸提交 `0–1` 的归一化坐标，服务端还原到原图，逐个比较指定顺序及 `27` 原图像素的点击容差。目标中心与容差保存在 Redis 私有答案中。

以下仅展示答案字段的格式，坐标是示例数据。正常接入由 SDK 提交。

```json
{"answer":{"points":[{"x":0.2,"y":0.3},{"x":0.5,"y":0.7},{"x":0.8,"y":0.3}]}}
```

### 静态语义九宫格（`semantic_grid`）

首版采用小汽车、船只、水果三类经检查的图片，共十二张。题目包含“请选择所有能在水上航行的交通工具”等语义描述，每题九张不同图片，含二至四张正确项。SDK 支持点选、取消、清空和键盘按钮操作。

服务端下发题目、`columns: 3` 和九个 `{id, image}`，每格使用本挑战的随机标识与 JPEG data URL。类别、文件名、原素材编号及正确集合保存在服务端。提交集合必须全部匹配，重复、未知、多选与漏选均拒绝，格子选择顺序不限。

以下是答案格式示例，实际标识由本次挑战提供。

```json
{"answer":{"tile_ids":["tile_example_a","tile_example_b"]}}
```

两类题型沿用三次尝试、过期、换题替换、站点/动作/上下文绑定和一次性凭证复核。HTML、Vue 与 React 自动识别新题面；部署时同时更新后端与 `0.8.0` 托管 SDK。旧站点使用上一节的完整题型命令明确授权。

### GIF 字母（`gif_letters`）

四个字母各占一个固定位置，四帧轮流隐藏一个位置。字母使用 Noto Sans SC 的不同字重和轻微旋转，画面有干扰线、弧线和网点。每帧 600 毫秒，默认播放两轮，可重播原题或换题。启用系统减弱动态效果时，动画等待用户点播放。答案为从左到右的四个英文字母，不区分大小写。

正式题面只下发 GIF 和说明，不发送答案字段；答案复用服务端校验与一次性凭证。此题型增加了交互方式，尚未评估抗识别强度。站点启用方式见[接入指南](docs/integration.md#gif-字母题)。

### 图片体积与素材范围

- 十二张新增素材以 `768 × 768` JPEG 保存，每张约 `64–133 KB`。九宫格实际下发 `192 × 192` 缩略图，每张约 `7–12 KB`。
- 当前文字点选题约 `12–15 KB`。官网主图使用约 `36 KB` WebP，三张品牌图的网页版本约 `51–77 KB`，原始插画保留供服务端与归档使用。
- Pages 按需加载单道题，换题再获取新样题，并在当前页面缓存，首次访问无需下载整套公开题库。
- 语义题库使用独立的审核标签清单。已有上传后台服务于旋转/滑块图库，语义图的自定义标注与运营界面尚待扩展。

素材和提示词见 [点选素材说明](docs/selection-assets.md)。十二张图片用于首版功能验证，真人完成率和抗识别效果待独立评估。动态多轮换图、图形顺序点选与复杂行为评分尚待实现。

## 9. 无感验证与策略升级

已实现提交时触发，以及按业务后端授权、近期交互复核和同一会话范围分流的规则。默认出题；只有业务后端在创建和复核时都明确启用，才接受免弹题的一次性凭证。参见[接入说明](docs/integration.md#提交时触发与免弹题)。网络信誉、行为评分与独立拒绝策略仍属后续工作；基础限流不变。

策略按业务场景配置：注册、登录和发送验证码可以有不同要求；前端不能自行选择较弱策略。题型升级要有次数与耗时上限，无法完成时给出受控替代途径，避免无限弹出更难的题目。

初期只承诺构建规则流程，不承诺达到成熟供应商的识别效果。是否加入模型，应依据独立标注的数据、业务滥用结果及规则基线评估。

## 10. 安全、体验与运维约束

以下是整体设计约束。当前版本已实现生命周期、原子消费、站点/动作/上下文绑定、基础限流、输入校验（包含分块请求的 32 KiB 上限）与本地演示隔离；密钥轮换、生产网关、完整无障碍替代路径等仍待补齐，不能据此宣称已可生产部署。

- **生命周期**：拟定挑战有效期 120 秒、单题最多 3 次答案尝试、通过凭证有效期 120 秒、会话有效期 300 秒；均由服务端配置并可缩短，凭证不得超过所属会话的有效期。这是星锁的初始设计值，需用真实接入数据调整。
- **一次性消费**：挑战通过、凭证签发和凭证消费采用原子操作；并发复核同一凭证最多一个成功。刷新、重试与并发请求均检查状态转换。
- **业务重试**：接入方以 `context_id` 或业务幂等键防止重复执行业务，保存复核结果处理网络重试；一次性凭证已消费后，不能再次调用复核并期待成功。若复核响应丢失且结果未保存，保守要求重新验证。
- **隔离与密钥**：租户、站点、环境分别隔离；密钥支持轮换与撤销，服务端保存验证所需的安全派生值。生产环境全程 HTTPS，不在日志、URL 或浏览器中暴露密钥。
- **来源与资产**：允许域名、Origin、CORS 和 CSP 共同约束正常接入；Origin/CORS 不是服务端身份认证。图片资产按挑战有效期管理，禁止共享缓存意外复用；业务服务端通过密钥与上下文完成最终验证。
- **限流与成本控制**：出题、刷新、失败尝试、会话及复核分别限流，结合站点、会话与网络信息，不仅依赖 IP；图片生成与题库请求设资源上限。
- **输入验证**：限制请求体、图片尺寸、事件数量和时间跨度；拒绝非有限坐标、越界进度、无效类型及不合理时间序列。客户端时间仅作信号，服务端时间控制到期。
- **隐私**：只采集本次验证需要的信号；不记录用户在其他输入框键入的内容，不采集密码或无关页面数据。挑战与原始交互原则上随短期状态到期删除；排障采样需单独配置、脱敏并限定保留期，不用于跨站追踪。
- **无障碍与触屏**：支持键盘焦点、可读状态提示、大点击区域、触屏取消与重新尝试；颜色题、图片题和拖动题提供适合的替代方式，减少动画偏好不影响完成验证。
- **故障处理**：区分验证失败与服务不可用，返回可重试状态。高风险业务默认不自动放行；低风险业务若要降级，由接入方预先配置并记录，SDK 不静默宣布成功。
- **测试隔离**：后续提供固定成功、失败和过期的测试站点配置，标注测试环境并与生产密钥隔离；不以秘密 URL 或隐藏参数作为生产绕过通道。

## 11. 实施路线与验收

### 第一阶段：迁移基础验证码，跑通接入闭环（最小版本已完成）

- 提取 StarDream 四类生成器，优先交付字母数字、纯数字与算术；颜色类通过可读性和替代方式检查后启用。
- 实现站点配置、会话、挑战、一次性凭证和 `siteverify`。
- 提供浏览器 SDK、Vue 3 封装和一个接入示例；演示与生产接口隔离。
- 验收：真实接入方后端可以完成闭环；错误、过期、刷新旧题、重复消费、并发复核、跨站点/动作/上下文使用均按预期拒绝。

### 第二阶段：直线与贝塞尔滑块（最小版本已完成）

- 已实现四种图形、直线/曲线路径、独立贝塞尔缓动、旋转、多缺口及服务端位置/角度判定；行为轨迹采集与评分留待第四阶段。
- 已验收：桌面跨源网页与 390 像素官网完成两种滑块的服务端复核；自动检查覆盖三种轨道宽度、取消和尺寸变化。真实触屏设备与完整高分屏矩阵仍待验证，详见 [验证记录](docs/verification.md)。

### 第三阶段：点选与九宫格（首版已完成）

- 已实现文字顺序点选和静态语义九宫格，复用服务端生命周期、托管 SDK 与 Pages 试玩。
- 已检查归一化坐标、顺序与集合、错误重试、换题、过期、随机标识和图片大小。多轮换图、扩充语义分类与标签后台留待后续。

### 第四阶段：无感与按风险升级（规则版已实现）

- 建立规则基线、站点策略、有限次数的题型升级和基础观测，再依据数据评估模型。
- 验收：明确无感通过率、交互触发率、完成率、耗时和业务滥用结果；不以交互通过率替代真实安全效果，不在无标注数据时宣称误放率或误拦率。

## 12. 如何验证后续实现

- 生成器：字符集、算术答案、唯一性、字体缺失和图片边界。
- 协议与安全状态：目标判定参数不外泄、生命周期、尝试限制、凭证绑定及并发一次性消费；短期状态检查使用真实 Redis 集成测试。
- 前端交互：鼠标、触屏、键盘、缩放、刷新、超时、重复提交和销毁清理。
- 性能与质量：分开统计初始化延迟、出图耗时、复核延迟、出题失败率与限流量，再测定初始容量；上线前用约定的设备和网络条件建立基线，不预写未经测量的 QPS 或可用性承诺。

安装、运行和测试命令见文档开头。[本次验证记录](docs/verification.md) 区分自动检查、浏览器检查和尚未验证的范围。

## 13. 参考资料

产品与接入方式可参考以下官方文档；星锁自己的有效期、题型、策略与协议以上述设计及后续实现为准。

- [Google reCAPTCHA v3](https://developers.google.com/recaptcha/docs/v3)
- [Google reCAPTCHA 服务端复核](https://developers.google.com/recaptcha/docs/verify)
- [hCaptcha 开发文档](https://docs.hcaptcha.com/)

## 许可证

[MIT](LICENSE) © 2026 StarDreamTech。
