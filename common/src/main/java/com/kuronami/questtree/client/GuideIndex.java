package com.kuronami.questtree.client;

import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.function.Predicate;

/**
 * The item-to-page index used by the guide key. It depends on the model and the recipe manager, never on progress, so
 * it is built once per generation instead of on every sync. Whether the player may open a page does depend on progress
 * (a hidden chapter unlocks, a node becomes visible), so the index keeps every candidate and the caller checks that when
 * the key is pressed. The parsing is injected and needs no Minecraft classes.
 */
final class GuideIndex {

    private GuideIndex() {
    }

    /** A node's already parsed description (built with the model) and the chapter it sits in. */
    record Page(String key, String chapter, List<FtbText.Line> description, boolean reading) {
    }

    /** A page that names an item, kept with its chapter so visibility can be checked at lookup time. */
    record Ref(String key, String chapter) {
    }

    /**
     * Items named in a description to every page that names them, in the order they should be tried: reading pages
     * first, then quests that merely mention the item.
     */
    static Map<String, List<Ref>> byItem(List<Page> pages, Function<String, Collection<String>> recipeItems) {
        Map<String, List<Ref>> readings = new LinkedHashMap<>();
        Map<String, List<Ref>> mentions = new LinkedHashMap<>();
        for (Page page : pages) {
            if (page.description().isEmpty()) {
                continue;
            }
            Map<String, List<Ref>> target = page.reading() ? readings : mentions;
            Ref ref = new Ref(page.key(), page.chapter());
            for (String spec : GuideItems.itemsFromLines(page.description(), recipeItems)) {
                List<Ref> refs = target.computeIfAbsent(spec, k -> new ArrayList<>());
                if (!refs.contains(ref)) {
                    refs.add(ref);
                }
            }
        }
        for (var mention : mentions.entrySet()) {
            readings.computeIfAbsent(mention.getKey(), k -> new ArrayList<>()).addAll(mention.getValue());
        }
        return readings;
    }

    /** The first page for this item the player can open now, or null. */
    static String firstOpenable(String id, Map<String, List<Ref>> byItem, Predicate<Ref> openable) {
        for (Ref ref : byItem.getOrDefault(id, List.of())) {
            if (openable.test(ref)) {
                return ref.key();
            }
        }
        return null;
    }

    /**
     * Whether the cached index still answers for this generation. A null recipe generation means recipes were not
     * loaded when asked, so the result is never fixed to that state and can be built again once they arrive.
     */
    static boolean fresh(Object builtModel, Object builtRecipes, Object model, Object recipes) {
        return builtRecipes != null && builtModel == model && builtRecipes == recipes;
    }

    /** The guide key reads the explanation first; the open key keeps the old wants-first order. */
    static String pickFor(String id, List<String> wants, List<String> tags, Map<String, List<Ref>> byItem,
            Predicate<Ref> openable, boolean preferGuide) {
        if (preferGuide) {
            String page = firstOpenable(id, byItem, openable);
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
        return firstOpenable(id, byItem, openable);
    }
}
