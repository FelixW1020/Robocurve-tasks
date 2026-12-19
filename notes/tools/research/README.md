# Scripts behind section 3.6

These reproduce the 19 November 2026 analysis of every pull request in `robocurve/benchmark-tasks`.

1. Download the pull requests with their review comments (about 2,800; needs the GitHub CLI):

   ```bash
   gh api graphql --paginate -f query='
   query($endCursor: String) {
     repository(owner:"robocurve", name:"benchmark-tasks") {
       pullRequests(first: 50, after: $endCursor, orderBy:{field:CREATED_AT, direction:ASC}) {
         pageInfo { hasNextPage endCursor }
         nodes {
           number title state createdAt mergedAt closedAt headRefName
           author { login }
           labels(first:10){ nodes { name } }
           comments(first: 40) { totalCount nodes { createdAt body } }
         }
       }
     }
   }' --jq '.data.repository.pullRequests.nodes[] | {n:.number, t:.title, s:.state, c:.createdAt, m:.mergedAt, x:.closedAt, a:.author.login, l:[.labels.nodes[].name], cc:.comments.totalCount, cm:[.comments.nodes[] | {d:.createdAt, b:.body}]} | @json' > prs.jsonl
   ```

2. `python3 an1.py prs.jsonl` prints outcomes, the daily acceptance share, what happens after a sent-back review
   and the review turnaround, and writes `parsed.json` beside `prs.jsonl`.
3. `python3 an2.py parsed.json` tabulates the flags and criteria in final and sent-back reviews.
4. `an3.py <dir>` and `an4.py <dir>` expect `parsed.json` and `accepted.json` in `<dir>`. `accepted.json` is a list
   of every `tasks/*/task.json` in upstream main (each with `_folder` and `_files` added). They print the accepted
   tasks' profile, title features, and the themes in the reviewers' importance statements.

Category counts in section 3.6 came from the task board, which needs a signed-in browser.
