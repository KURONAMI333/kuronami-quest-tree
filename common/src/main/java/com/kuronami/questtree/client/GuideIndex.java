package com.kuronami.questtree.client;

import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Function;

/**
 * The item-to-page index used by the guide key. It depends on the model and the recipe manager, never on progress, so
 * it is built once per generation instead of on every sync. The parsing is injected and needs no Minecraft classes.
 */
final class GuideIndex {

    private GuideIndex() {
    }

    /** A node's already parsed description (built with the model), with the player's visibility resolved by the caller. */
    record Page(String key, List<FtbText.Line> description, boolean reading, boolean visible) {
    }

    /**
     * Items named in a description to the page that explains them. A reading page owns the item; a quest that merely
     * mentions the item only fills a slot nothing else claimed.
     */
    static Map<String, String> byItem(List<Page> pages, Function<String, Collection<String>> recipeItems) {
        Map<String, String> byItem = new LinkedHashMap<>();
        Map<String, String> questMentions = new LinkedHashMap<>();
        for (Page page : pages) {
            if (!page.visible() || page.description().isEmpty()) {
                continue;
            }
            Map<String, String> target = page.reading() ? byItem : questMentions;
            for (String spec : GuideItems.itemsFromLines(page.description(), recipeItems)) {
                target.putIfAbsent(spec, page.key());
            }
        }
        for (var mention : questMentions.entrySet()) {
            byItem.putIfAbsent(mention.getKey(), mention.getValue());
        }
        return byItem;
    }

    /**
     * Whether the cached index still answers for this generation. A null recipe generation means recipes were not
     * loaded when asked, so the result is never fixed to that state and can be built again once they arrive.
     */
    static boolean fresh(Object builtModel, Object builtRecipes, Object model, Object recipes) {
        return builtRecipes != null && builtModel == model && builtRecipes == recipes;
    }

    /** The guide key reads the explanation first; the open key keeps the old wants-first order. */
    static String pickFor(String id, List<String> wants, List<String> tags, Map<String, String> byItem, boolean preferGuide) {
        if (preferGuide) {
            String page = byItem.get(id);
            if (page != null) {
                return page;
            }
        }
        if (!wants.isEmpty()) {
            return wants.get(0);
        }
        if (!tags.isEmpty()) {
            return tags.get(0);
        }
        return byItem.get(id);
    }
}
