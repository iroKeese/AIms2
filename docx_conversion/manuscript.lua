-- Numbering of sections / figures / tables / appendices, cross-references,
-- hypothesis block and placement of the reference list for the Word version.

local labels = {}          -- label -> printed number
local sec = {0, 0, 0}
local in_appendix = false
local fig_n, tab_n = 0, 0

local in_refs = false
local ref_paras = pandoc.Blocks{}

local function page_break()
  return pandoc.RawBlock("openxml", '<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
end

local function letter(n) return string.char(string.byte("A") + n - 1) end

local function is_marker(blk, word)
  return blk.t == "Para" and #blk.content == 1 and blk.content[1].t == "Str"
     and blk.content[1].text == word
end

local function number_header(h)
  if h.level > 3 or h.classes:includes("unnumbered") then return h end
  sec[h.level] = sec[h.level] + 1
  for l = h.level + 1, 3 do sec[l] = 0 end
  local parts = {}
  for l = 1, h.level do
    if l == 1 and in_appendix then parts[#parts + 1] = letter(sec[1])
    else parts[#parts + 1] = tostring(sec[l]) end
  end
  local num = table.concat(parts, ".")
  if h.identifier ~= "" then labels[h.identifier] = num end
  h.content:insert(1, pandoc.Space())
  h.content:insert(1, pandoc.Str(num))
  return h
end

local function prefix_caption(caption, text)
  local long = caption.long
  if #long == 0 then
    caption.long = pandoc.Blocks{pandoc.Plain{pandoc.Str(text)}}
  else
    long[1].content:insert(1, pandoc.Space())
    long[1].content:insert(1, pandoc.Str(text))
  end
  return caption
end

local function fix_hyp(div)
  -- pandoc renders the theorem as "H 1." + italic body; the paper has "H1." + upright body
  local para = div.content[1]
  local out = pandoc.Inlines{pandoc.Strong{pandoc.Str("H1.")}}
  local seen_head = false
  for _, il in ipairs(para.content) do
    if not seen_head then
      if il.t == "Strong" then seen_head = true end
    elseif il.t == "Emph" then
      out:extend(il.content)
    elseif il.t == "Space" then
      out:insert(pandoc.Space())
    elseif il.t == "Str" and il.text == "." then
      -- the full stop after the theorem number is already part of "H1."
    else
      out:insert(il)
    end
  end
  return pandoc.Para(out)
end

local function promote_second_header_row(tbl)
  -- Table 2: the column-label row sits below a spanning header and belongs to the head
  local body = tbl.bodies[1]
  local row = table.remove(body.body, 1)
  tbl.head.rows:insert(row)
  return tbl
end

-- pass 1: number things in document order ------------------------------------
local function number_blocks(blocks)
  local out = pandoc.Blocks{}
  for _, blk in ipairs(blocks) do
    if is_marker(blk, "APPENDIXSTARTPLACEHOLDER") then
      in_appendix = true
      sec = {0, 0, 0}
    elseif is_marker(blk, "REFLISTSTART") then
      in_refs = true
    elseif is_marker(blk, "REFLISTEND") then
      in_refs = false
      out:insert(pandoc.Div(ref_paras, pandoc.Attr("", {}, {["custom-style"] = "Bibliography"})))
      out:insert(page_break())
    elseif in_refs then
      ref_paras:insert(blk)
    elseif blk.t == "Header" and blk.identifier == "references" then
      out:insert(page_break())
      out:insert(blk)
    elseif blk.t == "Header" then
      out:insert(number_header(blk))
    elseif blk.t == "Figure" then
      fig_n = fig_n + 1
      if blk.identifier ~= "" then labels[blk.identifier] = tostring(fig_n) end
      blk.caption = prefix_caption(blk.caption, "Figure " .. fig_n .. ":")
      out:insert(blk)
    elseif blk.t == "Div" and blk.classes:includes("hyp") then
      out:insert(fix_hyp(blk))
    elseif blk.t == "Div" then
      local has_table = false
      for i, inner in ipairs(blk.content) do
        if inner.t == "Table" then
          has_table = true
          tab_n = tab_n + 1
          if blk.identifier ~= "" then labels[blk.identifier] = tostring(tab_n) end
          inner.caption = prefix_caption(inner.caption, "Table " .. tab_n .. ":")
          if blk.identifier == "tab:mismatch" then
            inner = promote_second_header_row(inner)
          end
          blk.content[i] = inner
        end
      end
      if has_table then
        out:extend(blk.content)      -- drop the wrapper, keep the table
      else
        blk.content = number_blocks(blk.content)
        out:insert(blk)
      end
    else
      out:insert(blk)
    end
  end
  return out
end

-- pass 2: cross-references become plain numbers ------------------------------
local function fix_ref(link)
  if link.attributes["reference-type"] == "ref" then
    local lab = link.attributes["reference"]
    local num = labels[lab]
    if not num then
      io.stderr:write("WARNING: unresolved reference " .. tostring(lab) .. "\n")
      return link.content
    end
    return pandoc.Str(num)
  end
end

-- line breaks inside table cells (marked TBLBRK by the preprocessing step)
local function cell_breaks(inlines)
  local out, changed = pandoc.Inlines{}, false
  for _, il in ipairs(inlines) do
    if il.t == "Str" and il.text == "TBLBRK" then
      changed = true
      if #out > 0 and out[#out].t == "Space" then out:remove(#out) end
      out:insert(pandoc.LineBreak())
    elseif il.t == "Space" and #out > 0 and out[#out].t == "LineBreak" then
      -- drop the space that followed the marker
    else
      out:insert(il)
    end
  end
  if changed then return out end
end

function Pandoc(doc)
  doc.blocks = number_blocks(doc.blocks)
  doc = doc:walk{Link = fix_ref, Inlines = cell_breaks}
  local expect = {figures = {fig_n, 4}, tables = {tab_n, 5}}
  for k, v in pairs(expect) do
    if v[1] ~= v[2] then
      io.stderr:write(("WARNING: %d %s numbered, expected %d\n"):format(v[1], k, v[2]))
    end
  end
  return doc
end
