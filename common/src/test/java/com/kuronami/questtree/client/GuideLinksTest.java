package com.kuronami.questtree.client;

import org.junit.jupiter.api.Test;

import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

/** Tree -> page and page -> tree keep the same node; both are written as quest links in the same way. */
class GuideLinksTest {

    @Test
    void pageReturnTargetIsTheNodeItWasOpenedFrom() {
        String node = "guide:intro/forge";
        String pageLink = "{quest:" + node + " Read}";
        FtbText.Token token = FtbText.descriptionLines(pageLink).stream()
                .flatMap(line -> line.tokens().stream())
                .filter(t -> t.kind() == FtbText.Token.Kind.QUEST)
                .findFirst().orElseThrow();
        assertEquals(node, token.target());
        assertEquals(node, GuideLinks.pageTarget(token.target()));
        assertEquals(node, GuideLinks.resolveQuestTarget(GuideLinks.pageTarget(node), null));
    }

    @Test
    void aBareLinkTargetBelongsToTheCurrentChapter() {
        assertEquals("guide:intro/forge", GuideLinks.resolveQuestTarget("forge", "guide:intro"));
        assertEquals("other:chapter/forge", GuideLinks.resolveQuestTarget("other:chapter/forge", "guide:intro"));
        assertEquals("", GuideLinks.resolveQuestTarget(null, "guide:intro"));
    }

    @Test
    void aConverterDescriptionRoundTripsThroughTheParser() {
        String raw = "説明 {quest:guide:intro/iron 鉄の時代}\\n{embed:minecraft:iron_pickaxe}";
        List<FtbText.Line> lines = FtbText.descriptionLines(raw);
        assertTrue(lines.stream().flatMap(l -> l.tokens().stream())
                .anyMatch(t -> t.kind() == FtbText.Token.Kind.QUEST
                        && t.target().equals("guide:intro/iron")));
        assertTrue(lines.stream().flatMap(l -> l.tokens().stream())
                .anyMatch(t -> t.kind() == FtbText.Token.Kind.RECIPE_EMBED
                        && t.target().equals("minecraft:iron_pickaxe")));
        assertTrue(lines.stream().flatMap(l -> l.tokens().stream())
                .anyMatch(t -> t.kind() == FtbText.Token.Kind.QUEST && t.text().contains("鉄の時代")));
    }
}
