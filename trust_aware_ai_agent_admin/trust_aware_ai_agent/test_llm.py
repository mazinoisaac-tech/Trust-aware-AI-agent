from llm_parser import parse_with_llm

request = """Tell Ola that it was wonderful having him work for us and that we would like to see him next week. Also send him a heartwarming congratulations message on making partner at his firm. His email is: mazinoisaac@gmail.com and the subject should be something warm."""

result = parse_with_llm(request)

print(result)