package com.chigusa.jsncosmetics;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;

import java.util.List;

/** 衣装アイテム。性能はなく、見た目だけ */
public class CosmeticItem extends Item {
    public final JsnCosmetics.Spec spec;

    public CosmeticItem(JsnCosmetics.Spec spec, Properties props) {
        super(props);
        this.spec = spec;
    }

    @Override
    public void appendHoverText(ItemStack stack, TooltipContext ctx, List<Component> tip, TooltipFlag flag) {
        tip.add(Component.translatable("tooltip.jsn_cosmetics.slot", Component.translatable("curios.identifier." + spec.slot())).withStyle(ChatFormatting.GRAY));
        tip.add(Component.translatable("tooltip.jsn_cosmetics.look").withStyle(ChatFormatting.DARK_GRAY));
        if (!spec.hides().isEmpty()) {
            String parts = String.join("・", spec.hides().stream().map(h -> switch (h) {
                case "head" -> "ヘルメット";
                case "chest" -> "チェストプレート";
                case "legs" -> "レギンス";
                default -> "ブーツ";
            }).toList());
            tip.add(Component.translatable("tooltip.jsn_cosmetics.hides", parts).withStyle(ChatFormatting.DARK_GRAY));
        }
    }
}
