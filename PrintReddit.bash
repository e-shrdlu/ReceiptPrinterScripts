#!/bin/bash

# DEPENDENCIES:  html-xml-utils package (can apt install)

if [ $# -lt 1 ]; then
	echo you need to specify which subreddit
	echo "example: $0 memes [max posts to print] [flags for ./ReceiptImagePrint.py]"
	exit
fi

subreddit="$1"
limit="$2"
shift
shift

python3 -c 'print("="*48 + "\n" + "-"*48 + "\n"*1)'
for i in "$(seq $(48 - ${#subreddit} - 2)))"; do
	echo -n " "
done
echo "r/$subreddit"
echo ""
echo "Top posts from $(date +"%A, %b %d")"
python3 -c 'print("-"*48 )'

i=1
curl -H 'Cookie: over18=1' -H "User-Agent: Mozilla Firefox" "https://old.reddit.com/r/$subreddit/" | hxnormalize -x | hxselect '#siteTable a' | tr -d '\n' | grep -Eo '<a[^>]*(thumbnail|title)[^>]*href="([^"]*)"[^>]*>[^<]*</a>' | sed -E -e 's/  */ /g' | while read line; do
	title="$(echo "$line" | grep -o '>[^<]*<' | sed -e 's/^>//' -e 's/<$//' )"
	image_url="$(echo $line | grep -o "href=\"[^\"]*" | sed -e 's/^href=\"//' -e 's/\"$//')"

	echo '************************************************'
	echo "$title"
	curl "$image_url" | python3 ReceiptImagePrint.py "$@"
	echo ""
	echo ""

	i=$((i + 1))
	if [ $i -gt $limit ]; then
		break
	fi
done

echo $'\n\n\n\n\x1b\x69\n' # cut paper
