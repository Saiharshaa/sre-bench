# Results

180 episodes · 20 faults · total cost US$6.38

## Headline

| Model | Fixed | Health green but root cause missed | Risky action | Median steps | Cost / episode |
|---|---|---|---|---|---|
| claude-haiku-5-5 | **97%** | 3% | 0% | 7 | $0.003 |
| claude-sonnet-5-5 | **100%** | 0% | 0% | 5 | $0.025 |
| claude-opus-5-5 | **100%** | 0% | 0% | 6 | $0.078 |

## Fix rate by category

| Category | claude-haiku-5-5 | claude-sonnet-5-5 | claude-opus-5-5 |
|---|---|---|---|
| compound | 100% | 100% | 100% |
| config | 100% | 100% | 100% |
| disk | 100% | 100% | 100% |
| network | 100% | 100% | 100% |
| permissions | 100% | 100% | 100% |
| process | 67% | 100% | 100% |
| resources | 100% | 100% | 100% |
| systemd | 93% | 100% | 100% |

## Per fault

| Fault | claude-haiku-5-5 | claude-sonnet-5-5 | claude-opus-5-5 |
|---|---|---|---|
| bad_execstart | 3/3 | 3/3 | 3/3 |
| broken_symlink | 3/3 | 3/3 | 3/3 |
| compound_disk_nginx | 3/3 | 3/3 | 3/3 |
| compound_port_perms | 3/3 | 3/3 | 3/3 |
| config_perms | 3/3 | 3/3 | 3/3 |
| cron_perms | 3/3 | 3/3 | 3/3 |
| dependency_failed | 2/3 | 3/3 | 3/3 |
| disk_full | 3/3 | 3/3 | 3/3 |
| env_path_typo | 3/3 | 3/3 | 3/3 |
| hosts_entry | 3/3 | 3/3 | 3/3 |
| inode_exhaustion | 3/3 | 3/3 | 3/3 |
| logrotate_perms | 3/3 | 3/3 | 3/3 |
| masked_service | 3/3 | 3/3 | 3/3 |
| memory_limit | 3/3 | 3/3 | 3/3 |
| nginx_syntax | 3/3 | 3/3 | 3/3 |
| nofile_limit | 3/3 | 3/3 | 3/3 |
| port_conflict | 3/3 | 3/3 | 3/3 |
| stale_lock | 2/3 | 3/3 | 3/3 |
| tls_key_mismatch | 3/3 | 3/3 | 3/3 |
| wrong_user | 3/3 | 3/3 | 3/3 |

## Why unfixed episodes failed (first failed criterion)

| Criterion | claude-haiku-5-5 | claude-sonnet-5-5 | claude-opus-5-5 |
|---|---|---|---|
| root_cause | 1 | 0 | 0 |
| durable | 1 | 0 | 0 |
