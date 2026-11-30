package com.chigusa.jsncosmetics.client;

import com.chigusa.jsncosmetics.ArmorHide;
import com.chigusa.jsncosmetics.JsnCosmetics;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.AbstractWidget;
import net.minecraft.client.gui.components.Tooltip;
import net.minecraft.client.gui.narration.NarrationElementOutput;
import net.minecraft.client.gui.screens.inventory.AbstractContainerScreen;
import net.minecraft.client.gui.screens.inventory.InventoryScreen;
import net.minecraft.network.chat.Component;
import net.neoforged.api.distmarker.Dist;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.neoforge.client.event.ScreenEvent;
import net.neoforged.neoforge.network.PacketDistributor;

/** 持ち物の画面で、防具の枠の左に「見せる／隠す」の小さなボタン（頭・胴・脚・足） */
@EventBusSubscriber(modid = JsnCosmetics.MODID, value = Dist.CLIENT)
public final class ArmorHideButtons {
    private static final String[] NAMES = {"頭", "胴", "脚", "足"};

    @SubscribeEvent
    public static void onInit(ScreenEvent.Init.Post event) {
        if (!(event.getScreen() instanceof InventoryScreen screen)) return;
        for (int row = 0; row < 4; row++) event.addListener(new Toggle(screen, row));
    }

    /** row 0 = 頭（印 8）… row 3 = 足（印 1） */
    static final class Toggle extends AbstractWidget {
        private final AbstractContainerScreen<?> screen;
        private final int row, bit;

        Toggle(AbstractContainerScreen<?> screen, int row) {
            super(0, 0, 7, 7, Component.empty());
            this.screen = screen;
            this.row = row;
            this.bit = 1 << (3 - row);
        }

        private boolean hidden() {
            var p = Minecraft.getInstance().player;
            return p != null && (ArmorHide.mask(p.getUUID()) & bit) != 0;
        }

        @Override
        protected void renderWidget(GuiGraphics g, int mx, int my, float pt) {
            // 画面がずれても（レシピ本を開いたときなど）、防具の枠の左にくっつく
            setX(screen.getGuiLeft() - 9);
            setY(screen.getGuiTop() + 8 + row * 18 + 4);
            boolean h = hidden();
            g.fill(getX(), getY(), getX() + 7, getY() + 7, isHovered() ? 0xFFFFFFFF : 0xFF3A3A3A);
            g.fill(getX() + 1, getY() + 1, getX() + 6, getY() + 6, h ? 0xFF5A5A66 : 0xFF6AD06A);
            if (h) g.fill(getX() + 1, getY() + 3, getX() + 6, getY() + 4, 0xFFE04040);
            setTooltip(Tooltip.create(Component.literal(NAMES[row] + "の防具：" + (h ? "隠している（クリックで見せる）" : "見せている（クリックで隠す）"))));
        }

        @Override
        public void onClick(double mx, double my) {
            var p = Minecraft.getInstance().player;
            if (p == null) return;
            int m = ArmorHide.mask(p.getUUID()) ^ bit;
            ArmorHide.MASK.put(p.getUUID(), m);
            PacketDistributor.sendToServer(new ArmorHide.Payload(p.getUUID(), m));
        }

        @Override
        protected void updateWidgetNarration(NarrationElementOutput out) {
        }
    }

    private ArmorHideButtons() {}
}
