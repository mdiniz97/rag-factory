-- CreateTable
CREATE TABLE "_ServiceTokenToWorkspace" (
    "A" TEXT NOT NULL,
    "B" TEXT NOT NULL
);

-- CreateIndex
CREATE UNIQUE INDEX "_ServiceTokenToWorkspace_AB_unique" ON "_ServiceTokenToWorkspace"("A", "B");

-- CreateIndex
CREATE INDEX "_ServiceTokenToWorkspace_B_index" ON "_ServiceTokenToWorkspace"("B");

-- AddForeignKey
ALTER TABLE "_ServiceTokenToWorkspace" ADD CONSTRAINT "_ServiceTokenToWorkspace_A_fkey" FOREIGN KEY ("A") REFERENCES "ServiceToken"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "_ServiceTokenToWorkspace" ADD CONSTRAINT "_ServiceTokenToWorkspace_B_fkey" FOREIGN KEY ("B") REFERENCES "Workspace"("id") ON DELETE CASCADE ON UPDATE CASCADE;
