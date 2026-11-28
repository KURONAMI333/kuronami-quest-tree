package com.kuronami.questtree.client;

import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** The explanation index follows the model and recipes, never progress, and only names pages the player can open. */
class GuideIndexTest {

    private static GuideIndex.Page page(String key, String body, boolean reading, boolean visible) {
        return new GuideIndex.Page(key, FtbText.descriptionLines(body), reading, visible);
    }

    @Test
    void hiddenAndInvisiblePagesNeverClaimAnItem() {
        Map<String, String> byItem = GuideIndex.byItem(List.of(
                page("secret/page", "{item:minecraft:raw_iron}", true, false),
                page("open/page", "{item:minecraft:raw_iron}", true, true)), id -> List.of());
        assertEquals("open/page", byItem.get("minecraft:raw_iron"));
        assertFalse(byItem.containsKey("secret/page"));
    }

    @Test
    void readingPageWinsOverAQuestThatMentionsTheItem() {
        Map<String, String> byItem = GuideIndex.byItem(List.of(
                page("quest/first", "{item:minecraft:raw_iron}", false, true),
                page("guide/smelting", "{item:minecraft:raw_iron}", true, true)), id -> List.of());
        assertEquals("guide/smelting", byItem.get("minecraft:raw_iron"));
    }

    @Test
    void embeddedRecipeItemsAreIndexedFromTheAlreadyParsedLines() {
        Map<String, String> byItem = GuideIndex.byItem(
                List.of(page("guide/smelting", "{embed:minecraft:iron_ingot}", true, true)),
                id -> id.equals("minecraft:iron_ingot")
                        ? List.of("minecraft:raw_iron", "minecraft:iron_ingot") : List.of());
        assertEquals("guide/smelting", byItem.get("minecraft:raw_iron"));
        assertEquals("guide/smelting", byItem.get("minecraft:iron_ingot"));
    }

    @Test
    void aNewModelOrRecipeGenerationRebuildsButAnUnloadedOneDoesNotFixTheIndex() {
        Object model = new Object();
        Object recipes = new Object();
        assertTrue(GuideIndex.fresh(model, recipes, model, recipes));
        assertFalse(GuideIndex.fresh(model, recipes, model, new Object()));
        assertFalse(GuideIndex.fresh(model, recipes, new Object(), recipes));
        assertFalse(GuideIndex.fresh(model, recipes, model, null));
    }

    @Test
    void guideKeyReadsThePageFirstWhileOpenKeyKeepsWantsFirst() {
        Map<String, String> byItem = Map.of("minecraft:raw_iron", "guide/smelting");
        assertEquals("quest/want", GuideIndex.pickFor("minecraft:raw_iron",
                List.of("quest/want"), List.of("quest/tag"), byItem, false));
        assertEquals("guide/smelting", GuideIndex.pickFor("minecraft:raw_iron",
                List.of("quest/want"), List.of("quest/tag"), byItem, true));
        assertEquals("quest/tag", GuideIndex.pickFor("minecraft:raw_iron",
                List.of(), List.of("quest/tag"), byItem, false));
        assertNull(GuideIndex.pickFor("minecraft:coal", List.of(), List.of(), byItem, true));
    }
}
