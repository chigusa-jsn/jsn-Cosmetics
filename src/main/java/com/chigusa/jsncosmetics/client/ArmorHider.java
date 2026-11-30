package com.chigusa.jsncosmetics.client;

import com.chigusa.jsncosmetics.CosmeticItem;
import com.chigusa.jsncosmetics.JsnCosmetics;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ClientTickEvent;
import net.neoforged.neoforge.client.event.RenderLivingEvent;
import top.theillusivec4.curios.api.CuriosApi;
import top.theillusivec4.curios.api.type.inventory.ICurioStacksHandler;

import java.util.HashMap;
import java.util.Map;

/**
 * 衣装をつけているあいだ、その部分の鎧を「描くときだけ」かくす。
 * （描く直前に鎧を一時的に外して、描き終わったらすぐ戻す。画面の上だけで、サーバーには何も送らない）
 */
@EventBusSubscriber(modid = JsnCosmetics.MODID, value = Dist.CLIENT)
public final class ArmorHider {
    /** 外している鎧：プレイヤー → [足, 脚, 胴, 頭] */
    private static final Map<Player, ItemStack[]> HIDDEN = new HashMap<>();

    @SubscribeEvent
    public static void pre(RenderLivingEvent.Pre<?, ?> e) {
        if (!(e.getEntity() instanceof Player p)) return;
        restore(p);
        boolean[] hide = new boolean[4];
        CuriosApi.getCuriosInventory(p).ifPresent(inv -> {
            for (String slot : new String[]{"cos_head", "cos_face", "cos_outfit", "cos_tail"}) {
                ICurioStacksHandler h = inv.getCurios().get(slot);
                if (h == null) continue;
                for (int i = 0; i < h.getSlots(); i++) {
                    ItemStack s = h.getStacks().getStackInSlot(i);
                    boolean visible = i >= h.getRenders().size() || h.getRenders().get(i);
                    if (!visible || !(s.getItem() instanceof CosmeticItem c)) continue;
                    for (String part : c.spec.hides()) {
                        switch (part) {
                            case "feet" -> hide[0] = true;
                            case "legs" -> hide[1] = true;
                            case "chest" -> hide[2] = true;
                            case "head" -> hide[3] = true;
                            default -> { }
                        }
                    }
                }
            }
        });
        int mask = com.chigusa.jsncosmetics.ArmorHide.mask(p.getUUID());
        for (int i = 0; i < 4; i++) if ((mask & (1 << i)) != 0) hide[i] = true;
        ItemStack[] saved = null;
        for (int i = 0; i < 4; i++) {
            if (!hide[i] || p.getInventory().armor.get(i).isEmpty()) continue;
            if (saved == null) saved = new ItemStack[4];
            saved[i] = p.getInventory().armor.get(i);
            p.getInventory().armor.set(i, ItemStack.EMPTY);
        }
        if (saved != null) HIDDEN.put(p, saved);
    }

    @SubscribeEvent
    public static void post(RenderLivingEvent.Post<?, ?> e) {
        if (e.getEntity() instanceof Player p) restore(p);
    }

    /** 念のため：描き終わりの合図が来なかったときも、次の tick で必ず戻す */
    @SubscribeEvent
    public static void tick(ClientTickEvent.Pre e) {
        if (!HIDDEN.isEmpty()) {
            for (Player p : HIDDEN.keySet().toArray(new Player[0])) restore(p);
        }
    }

    private static void restore(Player p) {
        ItemStack[] saved = HIDDEN.remove(p);
        if (saved == null) return;
        for (int i = 0; i < 4; i++) {
            if (saved[i] != null && p.getInventory().armor.get(i).isEmpty()) p.getInventory().armor.set(i, saved[i]);
        }
    }

    private ArmorHider() {}
}
