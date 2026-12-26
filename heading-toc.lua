-- Pandoc 3.15 writer wrapper for LaTeX fragments.
local function bounds(s)
  local at = s:match("^\\[a-z]+()%[")
  if not at then return end
  local braces, square, nested, i = 0, 1, false, at + 1
  while i <= #s do
    local c = s:sub(i, i)
    if c == "\\" then i = i + 1
    elseif c == "{" then braces = braces + 1
    elseif c == "}" then
      braces = braces - 1
      if braces < 0 then return end
    elseif c == "[" and braces == 0 then
      square, nested = square + 1, true
    elseif c == "]" and braces == 0 then
      square = square - 1
      if square == 0 then
        if s:sub(i + 1, i + 1) == "{" then return at, i, nested end
        return
      end
    end
    i = i + 1
  end
end

function Writer(doc, opts)
  if opts.template or opts.number_sections then
    error("heading-toc.lua only supports fragments without --number-sections")
  end
  local latex = pandoc.write(doc, "latex", opts)
  local raw = false
  doc:walk({RawBlock = function() raw = true end})
  if raw then return latex end
  local patches = {}
  local function render(h)
    return pandoc.write(pandoc.Pandoc({h}, doc.meta), "latex", opts):gsub("%s+$", "")
  end
  for _, h in ipairs(doc.blocks) do
    if h.t == "Header" and #h.classes == 0 then
      local changed, unsupported, raw_inline = false, false, false
      local span_ids = {}
      local clean = pandoc.Plain(h.content):walk({
        Span = function(span)
          if span.identifier ~= "" then
            span_ids[span.identifier] = true
            changed = true
            return span.content
          end
        end,
        Note = function() changed = true; return {} end,
        Image = function() unsupported = true end,
        RawInline = function() raw_inline, unsupported = true, true end,
        Link = function() unsupported = true end,
      }).content
      if not raw_inline then
        local base = render(h)
        local a, b = latex:find(base, 1, true)
        if a and (a == 1 or latex:sub(a-1,a-1) == "\n")
          and (b == #latex or latex:sub(b+1,b+1) == "\n") and not latex:find(base, b+1, true) then
          for id in pairs(span_ids) do
            if id:match("^[A-Za-z0-9:_-]+$") then
              local target = "\\hypertarget{" .. id .. "}{}"
              local label = "\\label{" .. id .. "}"
              local first, last = latex:find(target, 1, true)
              local link = "\\hyperref[" .. id .. "]{"
              if first and first >= a and last <= b
                and not latex:find(target, last+1, true)
                and not latex:find(label, 1, true) and latex:find(link, 1, true) then
                patches[first] = {first = first, last = last, value = target .. label}
              end
            end
          end
          local i, j, nested = bounds(base)
          if nested then
            -- Group an emitted short title so TeX ignores its inner brackets.
            patches[a] = {first = a+i-1, last = a+j-1,
              value = "[{" .. base:sub(i+1, j-1) .. "}]"}
          elseif changed and not unsupported and #clean > 0 then
            if not i then
              i = base:match("^\\[a-z]+(){")
              j = i and (i - 1)
            end
            -- An empty anchor asks Pandoc to generate an optional title without adding visible text.
            clean:insert(pandoc.Span({}, pandoc.Attr("heading-toc-placeholder")))
            local probe = render(pandoc.Header(h.level, clean, h.attr))
            local p, q = bounds(probe)
            if i and p then
              local short = probe:sub(p + 1, q - 1):match("^%s*(.-)%s*$")
              if short ~= "" and not short:find("[", 1, true) and not short:find("]", 1, true) then
                patches[a] = {first = a+i-1, last = a+j-1, value = "[" .. short .. "]"}
              end
            end
          end
        end
      end
    end
  end
  local ordered = {}
  for _, p in pairs(patches) do ordered[#ordered+1] = p end
  table.sort(ordered, function(a,b) return a.first > b.first end)
  local limit = #latex + 1
  for _, p in ipairs(ordered) do
    if p.last < limit then
      latex = latex:sub(1, p.first-1) .. p.value .. latex:sub(p.last+1)
      limit = p.first
    end
  end
  return latex
end