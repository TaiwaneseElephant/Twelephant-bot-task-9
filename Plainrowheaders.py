import re, json, pywikibot
from pywikibot import textlib, pagegenerators

CLASS_PATTERN = re.compile(r'''(?<!\{\{(?!.*\}\})) *class\s*=\s*?["']?((?:[^"'=>](?!\=))+)["' ]''')

def save(site, page, func = lambda x:x, summary:str = "", max_retry_times:int = 3, **kargs) -> bool:
    if page.exists() and page.botMayEdit():
        original_text = page.text
    else:
      return False
    for _ in range(max_retry_times):
        try:
            page.text = func(site, original_text, **kargs)
            if page.text != original_text:
                page.save(summary, minor = True, bot=True)
                return True
            else:
                print("No difference.")
                return False
        except pywikibot.exceptions.EditConflictError:
            print(f"Warning! There is an edit conflict on page '{page.title()}'!", flush=True)
            original_text = page.get(force = True, get_redirect = False)
        except pywikibot.exceptions.LockedPageError:
            print(f"Warning! The edit attempt on page '{page.title()}' was disallowed because the page is protected!", flush=True)
            break
        except pywikibot.exceptions.AbuseFilterDisallowedError:
            print(f"Warning! The edit attempt on page '{page.title()}' was disallowed by the AbuseFilter!", flush=True)
            break
        except pywikibot.exceptions.SpamblacklistError:
            print(f"Warning! The edit attempt on page '{page.title()}' was disallowed by the SpamFilter because the edit add blacklisted URL!", flush=True)
            break
        except pywikibot.exceptions.TitleblacklistError:
            print(f"Warning! The edit attempt on page '{page.title()}' was disallowed because the title is blacklisted!", flush=True)
            break
        except pywikibot.exceptions.OtherPageSaveError as e:
            print(f"Warning! The edit attempt on page '{page.title()}' was disallowed due to {e}!", flush=True)
            break
    print(f"The attempt to edit the page '{page.title()}' was stopped because of the error.", flush=True)
    return False

def GetClasses(element:str):
    classtext = CLASS_PATTERN.search(element)
    if classtext is None:
        return []
    else:
        return classtext.group(1).split()

def ChangeClass(element:str, changetable:dict, addclass:bool = True):
    classes = GetClasses(element)
    changed = False
    for oldclass, newclass in changetable.items():
        if oldclass in classes:
            classes.remove(oldclass)
            changed = True
            if addclass and newclass not in classes:
                classes.append(newclass)
    if not changed:
        return element
    if len(classes) > 0:
        newclasstext = f' class="{" ".join(classes)}"'
    else:
        newclasstext = ""
    element, num = re.subn(CLASS_PATTERN, newclasstext, element)
    if num == 0 and len(classes) > 0:
        element += newclasstext
    return element.rstrip()

def pageprocess(site, text:str, title:str, template:str, table:dict, addrule, target_class:str, ignore_tags:str = None):
    content = text
    if ignore_tags is not None:
        content = content.replace("&#x2060;", "")
        temp = []
        def remove_ignore_tags(match):
            temp.append(match.group())
            return f"&#x2060;{len(temp)}&#x2060;"
        content = re.sub(rf"<({ignore_tags})(?: [^>\n/]*)?>[\s\S]*?</\1 *>", remove_ignore_tags, content, flags=re.IGNORECASE)
    add = addrule.search(site.expand_text(content, title)) is not None
    content = re.sub(rf"(?<![^\n])([^\S\n]*[*#:]*[^\S\n]*\{{\|)(.*class.*=.*{target_class}.*)", \
        lambda match : f"{(template + "\n") if add and (target_class in GetClasses(match.group(2))) else ''}{match.group(1)}{ChangeClass(match.group(2), table, add)}", \
        content, flags=re.IGNORECASE)
    if ignore_tags is not None:
        for i in range(len(temp)):
            content = content.replace(f"&#x2060;{i + 1}&#x2060;", temp[i], 1)
    return content

def main():
    site = pywikibot.Site("wikipedia:zh")
    try:
        config = json.loads(pywikibot.Page(site, "User:Twelephant-bot/task/9/config.json").text)
        if not config["Enable"]:
            print("Stop.")
            return
        template = config["template"]
        table = config["table"]
        addrule = re.compile(config["addrule"])
        target_class = config["target class"]
        ignore_tags = "|".join(config["ignore tags"])
        query = config["query"]
        namespaces = config["namespaces"]
        summary = config["summary"]
    except:
        print("Failed to load config.")
        return
    t = 0
    for page in pagegenerators.SearchPageGenerator(query, site=site, namespaces=namespaces, content=True):
        success = save(site, page, pageprocess, summary, title=page.title(), template=template, table=table, addrule=addrule, target_class=target_class, ignore_tags=ignore_tags)
        if success:
            t += 1
            if t == 100:
                return
            if t % 10 == 0:
                try:
                    config = json.loads(pywikibot.Page(site, "User:Twelephant-bot/task/9/config.json").text)
                    if not config["Enable"]:
                        print("Stop.")
                        return
                    template = config["template"]
                    table = config["table"]
                    addrule = re.compile(config["addrule"])
                    target_class =config["target class"]
                    ignore_tags = "|".join(config["ignore tags"])
                    summary = config["summary"]
                except:
                    print("Failed to load config.")
                    return
if __name__ == "__main__":
    main()
