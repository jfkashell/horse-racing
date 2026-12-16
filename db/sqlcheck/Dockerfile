# SQLCheck 1.3 (https://github.com/jarulraj/sqlcheck) — статический анализ SQL на антипаттерны.
# Образ собирается на агенте TeamCity один раз и дальше берётся из кэша Docker.
FROM ubuntu:18.04
ADD https://github.com/jarulraj/sqlcheck/releases/download/v1.3/sqlcheck-x86_64.deb /tmp/sqlcheck.deb
RUN apt-get update && apt-get install -y /tmp/sqlcheck.deb && rm -rf /var/lib/apt/lists/* /tmp/sqlcheck.deb
ENTRYPOINT ["sqlcheck"]
