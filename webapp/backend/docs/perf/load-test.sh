#!/usr/bin/env bash
# Đo p95 cho các API chính: 200 request mỗi API, 20 request đồng thời (mục 12.2).
# Yêu cầu: app chạy với profile perf (rate limit tắt) và dữ liệu PerfDataSeeder.
# Dùng: bash docs/perf/load-test.sh [base_url]
set -euo pipefail
BASE=${1:-http://localhost:8080/api/v1}
N=200
C=20

TOKEN=$(curl -s -X POST "$BASE/auth/login" -H 'Content-Type: application/json' \
  -d '{"email":"perf1@perf.local","password":"Password1"}' | sed -E 's/.*"accessToken":"([^"]+)".*/\1/')
AUTH="Authorization: Bearer $TOKEN"
POST_ID=$(curl -s "$BASE/feed?size=1" | sed -E 's/.*"items":\[\{"id":([0-9]+).*/\1/')
AUTHOR_ID=$(curl -s "$BASE/posts/$POST_ID" | sed -E 's/.*"author":\{"id":([0-9]+).*/\1/')

run() {
  local name=$1 url=$2 auth=${3:-}
  local times
  times=$(seq 1 $N | xargs -P $C -I{} curl -s -o /dev/null -w '%{http_code} %{time_total}\n' \
      ${auth:+-H "$auth"} "$url" | sort -k2 -n)
  local bad
  bad=$(echo "$times" | awk '$1 != 200' | wc -l)
  local p50 p95 max
  p50=$(echo "$times" | awk -v n=$N 'NR==int(n*0.50){printf "%.0f", $2*1000}')
  p95=$(echo "$times" | awk -v n=$N 'NR==int(n*0.95){printf "%.0f", $2*1000}')
  max=$(echo "$times" | tail -1 | awk '{printf "%.0f", $2*1000}')
  printf "| %-38s | %5s | %5s | %5s | %3s |\n" "$name" "$p50" "$p95" "$max" "$bad"
}

echo "| API | p50 ms | p95 ms | max ms | lỗi |"
echo "|---|---|---|---|---|"
run "FEED-01 khách" "$BASE/feed"
run "FEED-01 member" "$BASE/feed" "$AUTH"
run "POST-08 q + giá" "$BASE/posts/search?q=macbook%20air&minPrice=5000000&maxPrice=20000000" "$AUTH"
run "POST-08 danh mục, sort giá" "$BASE/posts/search?categoryId=2&sort=price_asc" "$AUTH"
run "POST-04 chi tiết bài" "$BASE/posts/$POST_ID" "$AUTH"
run "USER-04 bài người bán" "$BASE/users/$AUTHOR_ID/posts" "$AUTH"
run "SOC-07 bài đã lưu" "$BASE/users/me/saved-posts" "$AUTH"
run "CMT-01 bình luận" "$BASE/posts/$POST_ID/comments" "$AUTH"
run "MSG-02 hội thoại" "$BASE/conversations" "$AUTH"
run "NTF-01 thông báo" "$BASE/notifications" "$AUTH"
