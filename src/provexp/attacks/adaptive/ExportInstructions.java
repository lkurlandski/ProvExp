// Headless Ghidra post-script for the functional code attack (decision 42(b), Tier IV).
//
// Exports the boundaries of every instruction Ghidra decoded in an executable memory block, as
// image-base-relative addresses (RVAs), so the swap can map them to the current file's offsets even
// after an earlier edit shifted the file (RVAs are invariant under the attack's insertions). One
// line "rva length" per instruction (rva in hex, length in decimal); the first line is
// "# image_base <hex>". The output path is the script's one argument (headless passes trailing
// tokens as script arguments). See provexp.attacks.adaptive.disasm, which runs and reads this.
import ghidra.app.script.GhidraScript;
import ghidra.program.model.address.Address;
import ghidra.program.model.listing.Instruction;
import ghidra.program.model.listing.InstructionIterator;
import ghidra.program.model.mem.MemoryBlock;
import java.io.PrintWriter;

public class ExportInstructions extends GhidraScript {
    @Override
    public void run() throws Exception {
        String[] args = getScriptArgs();
        if (args.length < 1) {
            throw new IllegalArgumentException("ExportInstructions needs the output path as its argument");
        }
        long imageBase = currentProgram.getImageBase().getOffset();
        PrintWriter pw = new PrintWriter(args[0]);
        pw.println("# image_base " + Long.toHexString(imageBase));
        InstructionIterator it = currentProgram.getListing().getInstructions(true);
        long n = 0;
        while (it.hasNext()) {
            Instruction insn = it.next();
            Address a = insn.getAddress();
            MemoryBlock block = currentProgram.getMemory().getBlock(a);
            if (block == null || !block.isExecute()) {
                continue;  // only real code regions, matching the `cod` region (executable sections)
            }
            pw.println(Long.toHexString(a.getOffset() - imageBase) + " " + insn.getLength());
            n++;
        }
        pw.close();
        println("ExportInstructions: " + n + " instructions to " + args[0]);
    }
}
