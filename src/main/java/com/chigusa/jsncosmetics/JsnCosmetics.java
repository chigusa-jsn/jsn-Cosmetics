package com.chigusa.jsncosmetics;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.logging.LogUtils;
import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.neoforged.bus.api.IEventBus;
import net.neoforged.fml.common.Mod;
import net.neoforged.neoforge.registries.DeferredItem;
import net.neoforged.neoforge.registries.DeferredRegister;
import org.slf4j.Logger;

import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** jsn-Cosmetics：見た目だけのコスプレ衣装（Curios の「見た目」の枠につける） */
@Mod(JsnCosmetics.MODID)
public class JsnCosmetics {
    public static final String MODID = "jsn_cosmetics";
    public static final Logger LOGGER = LogUtils.getLogger();

    public static final DeferredRegister.Items ITEMS = DeferredRegister.createItems(MODID);
    public static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, MODID);

    /** 衣装1つの決まりごと：slot（cos_head など）、kind（model=立体 / outfit=服 / kigurumi=服＋フード＋しっぽ）、hides（かくす鎧） */
    public record Spec(String id, String slot, String kind, List<String> hides, boolean tail) {}

    public static final List<Spec> SPECS = new ArrayList<>();
    public static final Map<String, DeferredItem<CosmeticItem>> BY_ID = new LinkedHashMap<>();

    static {
        try (Reader r = new InputStreamReader(JsnCosmetics.class.getResourceAsStream("/jsn_cosmetics_specs.json"), StandardCharsets.UTF_8)) {
            JsonObject root = JsonParser.parseReader(r).getAsJsonObject();
            for (JsonElement e : root.getAsJsonArray("items")) {
                JsonObject o = e.getAsJsonObject();
                List<String> hides = new ArrayList<>();
                for (JsonElement h : o.getAsJsonArray("hides")) hides.add(h.getAsString());
                SPECS.add(new Spec(o.get("id").getAsString(), o.get("slot").getAsString(), o.get("kind").getAsString(), hides,
                        o.has("tail") && o.get("tail").getAsBoolean()));
            }
        } catch (Exception ex) {
            throw new IllegalStateException("jsn_cosmetics_specs.json を読めません", ex);
        }
        for (Spec s : SPECS) {
            BY_ID.put(s.id(), ITEMS.register(s.id(), () -> new CosmeticItem(s, new Item.Properties().stacksTo(1))));
        }
        TABS.register("main", () -> CreativeModeTab.builder()
                .title(Component.translatable("itemGroup." + MODID))
                .icon(() -> BY_ID.get("neko_mimi_white").get().getDefaultInstance())
                .displayItems((p, out) -> BY_ID.values().forEach(i -> out.accept(i.get())))
                .build());
    }

    public JsnCosmetics(IEventBus bus) {
        ITEMS.register(bus);
        TABS.register(bus);
    }
}
