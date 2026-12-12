# sub-speedtest

云端节点测速 → 输出可直接使用的 Clash / mihomo 订阅。

- **不占用本机带宽, 不暴露本机 IP**: 全部在 GitHub Actions 的免费云主机上运行
- 来源: 公开免费节点聚合仓库(见 `sources.txt`), **每周日 11:17(北京时间)自动更新**
- 筛选: 延迟 + 下载速度双重过滤, 只保留实测可用节点
- 输出: `front.yaml`(multiline YAML, 兼容 mihomo / mcode 内置解析器)

## 订阅地址

```
https://raw.githubusercontent.com/evangrubb/sub-speedtest/main/front.yaml
```

镜像(国内 raw 拉不动时):

```
https://cdn.jsdelivr.net/gh/evangrubb/sub-speedtest@main/front.yaml
https://ghfast.top/https://raw.githubusercontent.com/evangrubb/sub-speedtest/main/front.yaml
```

## 流程

```
sources.txt 中的订阅源
  → tools/merge_sources.py   合并去重(过滤广告/流量信息类节点)
  → clash-speedtest -fast    阶段 1:延迟筛选
  → clash-speedtest          阶段 2:下载速度筛选(2MB 小样本)
  → tools/extract_proxies.py 只保留 proxies 段
  → 提交 front.yaml + stats.txt
```

## 手动运行

Actions → speedtest → Run workflow,可自定义最大延迟 / 保留节点数。
每次运行的中间文件(merged/alive/tested)保留 3 天,便于排查。

## 说明

本仓库只包含公开采集的免费节点数据与通用脚本,不含任何个人或本机信息。
节点全部来自第三方公开渠道,可用性不做任何保证。
