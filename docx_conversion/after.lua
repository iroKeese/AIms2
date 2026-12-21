-- runs after citeproc: APA uses "and" (not "&") between two authors in narrative citations
function Cite(c)
  if c.citations[1].mode == "AuthorInText" then
    return c:walk{Str = function(s) if s.text == "&" then return pandoc.Str("and") end end}
  end
end
